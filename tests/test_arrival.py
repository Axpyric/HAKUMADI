import copy
import hashlib
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from core.arrival.observation import (
    ByteObservation, LocalFileAdapter, SourceDescription, TimeObservation, protect_reference,
)
from core.arrival.sidecar import build_sidecar, export_sidecar, key_id, verify_references, verify_sidecar
from core.arrival.store import EventStore
from core.registry.sqlite_registry import SQLiteRegistry
from core.receipt.service import verify_asset_against_receipt
from core.provenance.workflow import ProvenanceWorkflow
from security.signing.ed25519 import public_key_b64


WHEN = "2024-01-01T00:00:00Z"
SECRET = b"s" * 32


def token(value):
    return protect_reference(SECRET, "upload", value)


def observe(content):
    return ByteObservation(hashlib.sha256(content).hexdigest(), len(content))


def source(reference=None, *, stable=False, timestamps=()):
    return SourceDescription(
        "upload", reference_token=token(reference) if reference else None,
        reference_is_stable=stable, timestamps=timestamps,
    )


def arrival(store, key, content=b"one", **kwargs):
    return store.record_arrival(
        idempotency_key=token(key), source=kwargs.pop("source", source()),
        observed_at=kwargs.pop("observed_at", WHEN),
        observation=observe(content) if content is not None else None, **kwargs,
    )


def registry(path, content=b"one", ids=("asset-1",)):
    db = SQLiteRegistry(path)
    for asset_id in ids:
        db.register({
            "asset_id": asset_id, "sha256": observe(content).sha256,
            "original_path": "private", "filename": "private", "size_bytes": len(content),
            "media_type": "audio/test", "created_at": WHEN,
        })
    return path


def test_arrivals_retry_and_multiple_registry_matches(tmp_path):
    store = EventStore.create(tmp_path / "events.db", "node-a")
    reg = registry(tmp_path / "registry.db", ids=("a", "b"))
    first = arrival(store, "delivery-1", registry_path=reg)
    assert first["event_id"] == first["arrival_event_id"]
    assert first["idempotency_key"] == token("delivery-1")
    assert first == arrival(store, "delivery-1", registry_path=reg)
    second = arrival(store, "delivery-2", registry_path=reg)
    assert second["sequence"] == first["sequence"] + 1
    assert second["event_id"] != first["event_id"]
    assert second["previous_event_id"] == first["event_id"]
    assert second["ticker"]["dimensions"]["byte_observation"] == "KNOWN"
    assert first["ticker"]["asset_id"] is None
    assert first["ticker"]["matching_asset_ids"] == ["a", "b"]
    with pytest.raises(ValueError, match="different arrival"):
        arrival(store, "delivery-1", content=b"different", registry_path=reg)


def test_unknown_new_and_known_are_distinct(tmp_path):
    store = EventStore.create(tmp_path / "events.db", "node")
    reg = registry(tmp_path / "registry.db")
    assert arrival(store, "unknown", content=None, registry_path=reg)["ticker"]["dimensions"]["byte_observation"] == "UNKNOWN"
    assert arrival(store, "unqueried", content=b"unqueried")["ticker"]["dimensions"]["byte_observation"] == "UNKNOWN"
    assert arrival(store, "new", content=b"new", registry_path=reg)["ticker"]["dimensions"]["byte_observation"] == "NEW"
    assert arrival(store, "known", content=b"new")["ticker"]["dimensions"]["byte_observation"] == "KNOWN"
    with pytest.raises(sqlite3.OperationalError):
        arrival(store, "unavailable", registry_path=tmp_path / "missing.db")
    assert len(store.page()) == 4


def test_conflicting_lengths_are_not_treated_as_known_bytes(tmp_path):
    store = EventStore.create(tmp_path / "events.db", "node")
    arrival(store, "first")
    with pytest.raises(ValueError, match="conflicting byte length"):
        store.record_arrival(
            idempotency_key=token("different-length"), source=source(), observed_at=WHEN,
            observation=ByteObservation(observe(b"one").sha256, 4),
        )
    assert len(store.page()) == 1


def test_stable_source_change_and_conflicting_timestamps(tmp_path):
    store = EventStore.create(tmp_path / "events.db", "node")
    observations = (
        TimeObservation("created", "2020-01-01T00:00:00Z", "device"),
        TimeObservation("created", "2021-01-01T00:00:00Z", "export"),
    )
    a = arrival(store, "one", source=source("source-id", stable=True, timestamps=observations))
    changed = arrival(store, "two", content=b"two", source=source("source-id", stable=True))
    assert "conflicting_created_timestamps" in a["ticker"]["discrepancies"]
    assert changed["ticker"]["dimensions"]["relationship"] == "CHANGED"
    assert changed["ticker"]["relationship_refs"] == [a["event_id"]]
    other = arrival(store, "three", content=b"three", source=source("similar-filename", stable=True))
    assert other["ticker"]["dimensions"]["relationship"] == "UNRESOLVED"
    unstable = arrival(store, "four", content=b"four", source=source("source-id"))
    assert unstable["ticker"]["dimensions"]["relationship"] == "UNRESOLVED"
    assert "newly_created" not in json.dumps(changed)


def test_first_observed_uses_times_not_string_order(tmp_path):
    store = EventStore.create(tmp_path / "events.db", "node")
    arrival(store, "a", observed_at="2024-01-01T00:00:00.1Z")
    second = arrival(store, "b", observed_at="2024-01-01T00:00:00Z")
    assert second["ticker"]["first_observed_at"] == "2024-01-01T00:00:00+00:00"


def test_reconciliation_missing_and_mismatch_remain_distinct(tmp_path):
    store = EventStore.create(tmp_path / "events.db", "node")
    missing = {"checks": {"asset_to_certificate": {"status": "MISSING_CERTIFICATE"},
                          "certificate_to_manifest": {"status": "NOT_RUN"}}}
    mismatch = {"checks": {"asset_to_certificate": {"status": "MISMATCH"},
                           "certificate_to_manifest": {"status": "MATCH"}}}
    a = arrival(store, "a", reconciliation=missing)
    b = arrival(store, "b", reconciliation=mismatch, evidence_refs=[token("manifest")])
    assert a["ticker"]["reconciliation"]["asset_to_certificate"] == "MISSING_CERTIFICATE"
    assert b["ticker"]["reconciliation"]["asset_to_certificate"] == "MISMATCH"
    assert "reconciliation_discrepancy" in b["ticker"]["discrepancies"]
    assert a["ticker"]["dimensions"]["custody"] == "PENDING"


def test_append_only_corrections_pagination_and_consumer(tmp_path):
    path = tmp_path / "events.db"
    store = EventStore.create(path, "node")
    first = arrival(store, "a")
    updated = store.append_event(
        first["event_id"], "review", changes={"review": "INVESTIGATING"},
        evidence_refs=[token("evidence")], note="Needs review", occurred_at=WHEN,
        processing_state="PROCESSING", hash_verification="VERIFIED",
        reconciliation={"asset_to_certificate": "MISMATCH"},
    )
    store.append_event(
        first["event_id"], "correction", changes={"review": "RESOLVED"},
        evidence_refs=[], note="Reviewed", occurred_at=WHEN,
    )
    assert [event["sequence"] for event in store.page(limit=2)] == [1, 2]
    assert store.page(after=2)[0]["sequence"] == 3
    assert store.page()[0]["ticker"]["dimensions"]["review"] == "UNREVIEWED"
    assert updated["ticker"]["dimensions"]["review"] == "INVESTIGATING"
    assert updated["ticker"]["hash_verification"] == "VERIFIED"
    assert "reconciliation_discrepancy" in updated["ticker"]["discrepancies"]
    assert store.page(after=2)[0]["ticker"]["dimensions"]["review"] == "RESOLVED"
    assert store.page(after=2)[0]["ticker"]["evidence_refs"] == [token("evidence")]
    with sqlite3.connect(path) as db:
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            db.execute("DELETE FROM events")
        db.execute("CREATE TABLE projection (event_id TEXT PRIMARY KEY)")
    def handle(db, event):
        db.execute("INSERT INTO projection VALUES (?)", (event["event_id"],))
    assert store.consume_once("consumer", 1, handle) is True
    assert store.consume_once("consumer", 1, handle) is False
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM projection").fetchone()[0] == 1
    with pytest.raises(ValueError, match="custody"):
        store.append_event(first["event_id"], "verification", changes={"custody": "ACCEPTED"},
                           evidence_refs=[], note="no", occurred_at=WHEN)


def test_failed_insert_and_consumer_roll_back(tmp_path, monkeypatch):
    store = EventStore.create(tmp_path / "events.db", "node")
    insert = EventStore._insert
    def fail_after_insert(*args, **kwargs):
        insert(*args, **kwargs)
        raise sqlite3.OperationalError("simulated failure")
    with monkeypatch.context() as patch:
        patch.setattr(EventStore, "_insert", staticmethod(fail_after_insert))
        with pytest.raises(sqlite3.OperationalError, match="simulated"):
            arrival(store, "a")
    assert store.page() == []
    arrival(store, "a")
    with sqlite3.connect(store.path) as db:
        db.execute("CREATE TABLE projection (event_id TEXT PRIMARY KEY)")
    def fail_handler(db, event):
        db.execute("INSERT INTO projection VALUES (?)", (event["event_id"],))
        raise RuntimeError("consumer failed")
    with pytest.raises(RuntimeError, match="consumer failed"):
        store.consume_once("worker", 1, fail_handler)
    with sqlite3.connect(store.path) as db:
        assert db.execute("SELECT COUNT(*) FROM projection").fetchone()[0] == 0
    assert store.consume_once("worker", 1, lambda db, event: None) is True


def test_simultaneous_retries_are_one_event(tmp_path):
    path = tmp_path / "events.db"
    EventStore.create(path, "node")
    with ThreadPoolExecutor(max_workers=4) as executor:
        events = list(executor.map(lambda _: arrival(EventStore(path), "same"), range(4)))
    assert len({event["event_id"] for event in events}) == 1
    assert len(EventStore(path).page()) == 1


def test_sidecar_signatures_and_content_are_separate(tmp_path):
    key = Ed25519PrivateKey.generate()
    public = key.public_key()
    trusted = {key_id(public): public_key_b64(public)}
    original, manifest = b"original", b"manifest"
    sidecar = build_sidecar(asset_id="asset", arrival_event_id="arrival",
                            original_sha256=observe(original).sha256, original_byte_length=len(original),
                            manifest_sha256=observe(manifest).sha256, signer=key)
    portable = json.loads(export_sidecar(sidecar))
    assert verify_sidecar(portable, trusted)["status"] == "VALID"
    assert verify_sidecar(portable, {})["status"] == "UNKNOWN_KEY"
    assert verify_references(portable, original=original, manifest=manifest) == {"original": "MATCH", "manifest": "MATCH"}
    assert verify_references(portable, original=b"other") == {"original": "MISMATCH", "manifest": "NOT_CHECKED"}
    altered = copy.deepcopy(portable)
    altered["payload"]["arrival_event_id"] = "other"
    assert verify_sidecar(altered, trusted)["status"] == "INVALID"
    altered["signature"]["value"] = "not-base64!"
    assert verify_sidecar(altered, trusted)["status"] == "MALFORMED"
    altered["payload"]["signing_public_key"] = "not-base64!"
    assert verify_sidecar(altered, trusted)["status"] == "MALFORMED"
    different_key = Ed25519PrivateKey.generate()
    assert verify_sidecar(portable, {key_id(public): public_key_b64(different_key.public_key())})["status"] == "INVALID"


def test_original_unchanged_and_receipt_still_valid(tmp_path):
    original = tmp_path / "original.wav"
    original.write_bytes(b"fixture")
    before = original.read_bytes()
    workflow = ProvenanceWorkflow(tmp_path / "workflow")
    result = workflow.ingest(original)
    observed = LocalFileAdapter(original, source()).observe()
    store = EventStore.create(tmp_path / "events.db", "node")
    event = store.record_arrival(idempotency_key=token("delivery"), source=source(), observed_at=WHEN,
                                 observation=observed, registry_path=workflow.registry.path)
    assert event["ticker"]["asset_id"] == result["asset"]["asset_id"]
    assert original.read_bytes() == before
    assert verify_asset_against_receipt(original, result["receipt_path"])["valid"]
    receipt = json.loads(Path(result["receipt_path"]).read_text())
    assert verify_sidecar(receipt, {})["status"] == "MALFORMED"


def test_create_is_exclusive_and_invalid_cursor_fails(tmp_path):
    path = tmp_path / "events.db"
    store = EventStore.create(path, "node")
    with pytest.raises(FileExistsError):
        EventStore.create(path, "another")
    with pytest.raises(ValueError):
        store.page(after=-1)
    with pytest.raises(ValueError):
        store.page(limit=0)
    with pytest.raises(sqlite3.OperationalError):
        EventStore(tmp_path / "missing.db")
