import copy
import hashlib
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Event

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from core.arrival.observation import (
    ByteObservation, LocalFileAdapter, SourceDescription, TimeObservation, protect_reference,
)
from core.arrival.sidecar import build_sidecar, export_sidecar, key_id, verify_references, verify_sidecar
from core.arrival.store import EventStore
from core.arrival.store import _SCHEMA, SCHEMA_VERSION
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
        idempotency_key=token("review"),
        processing_state="PROCESSING", hash_verification="VERIFIED",
        reconciliation={"asset_to_certificate": "MISMATCH"},
    )
    store.append_event(
        first["event_id"], "correction", changes={"review": "RESOLVED"},
        evidence_refs=[], note="Reviewed", occurred_at=WHEN, idempotency_key=token("correction"),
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
                           evidence_refs=[], note="no", occurred_at=WHEN, idempotency_key=token("invalid"))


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


@pytest.mark.parametrize("managed", [True, False], ids=["managed", "default-sqlite"])
@pytest.mark.parametrize("operation", [
    "update", "delete", "insert-id", "insert-key", "insert-sequence",
    "replace-id", "replace-key", "replace-sequence", "insert-null-key",
])
def test_existing_event_cannot_be_replaced(tmp_path, managed, operation):
    path = tmp_path / "events.db"
    store = EventStore.create(path, "node")
    first = arrival(store, "original")
    with closing(store._connect() if managed else sqlite3.connect(path)) as db:
        assert db.execute("PRAGMA recursive_triggers").fetchone()[0] == int(managed)
        original = tuple(db.execute("SELECT * FROM events WHERE seq=?", (first["sequence"],)).fetchone())
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            if operation == "update":
                db.execute("UPDATE events SET event_json='changed' WHERE seq=?", (first["sequence"],))
            elif operation == "delete":
                db.execute("DELETE FROM events WHERE seq=?", (first["sequence"],))
            else:
                seq, event_id, arrival_id, event_type, key, request, payload = original
                if operation.endswith("-id"):
                    seq, key = None, token("new-key")
                elif operation.endswith("-key"):
                    seq, event_id = None, "new-event"
                else:
                    event_id, key = "new-event", token("new-key")
                if operation == "insert-null-key":
                    seq, event_id, key = None, "new-event", None
                statement = "INSERT OR REPLACE" if operation.startswith("replace") else "INSERT"
                db.execute(
                    statement + " INTO events VALUES (?,?,?,?,?,?,?)",
                    (seq, event_id, arrival_id, event_type, key, request, payload + "changed"),
                )
        db.rollback()
        assert tuple(db.execute("SELECT * FROM events WHERE seq=?", (first["sequence"],)).fetchone()) == original
        assert db.execute("SELECT COUNT(*) FROM events").fetchone()[0] == 1
    assert arrival(store, "new-delivery")["sequence"] == first["sequence"] + 1


@pytest.mark.parametrize("event_type", ["review", "correction", "verification", "classification"])
def test_all_event_types_have_idempotent_retries(tmp_path, event_type):
    store = EventStore.create(tmp_path / "events.db", "node")
    first = arrival(store, "delivery")
    args = {
        "idempotency_key": token(event_type), "changes": {"review": "INVESTIGATING"},
        "evidence_refs": [], "note": "Recorded", "occurred_at": WHEN,
    }
    recorded = store.append_event(first["event_id"], event_type, **args)
    assert set(recorded["detail"]) == {
        "changes", "evidence_refs", "note", "occurred_at", "processing_state",
        "hash_verification", "reconciliation", "relationship_refs",
    }
    later = store.append_event(
        first["event_id"], "review", idempotency_key=token("later-" + event_type),
        changes={"review": "RESOLVED"}, evidence_refs=[], note="Later", occurred_at=WHEN,
    )
    before = store.page()
    assert store.append_event(first["event_id"], event_type, **args) == recorded
    assert store.page() == before
    assert later["ticker"]["dimensions"]["review"] == "RESOLVED"
    assert [event["sequence"] for event in store.page(limit=2)] == [1, 2]
    assert store.page(after=2) == [later]


@pytest.mark.parametrize("change", [
    {"event_type": "correction"}, {"arrival_id": "different-arrival"},
    {"changes": {"review": "RESOLVED"}}, {"evidence_refs": [token("evidence")]},
    {"note": "Different"}, {"occurred_at": "2024-01-02T00:00:00Z"},
    {"processing_state": "PROCESSING"}, {"hash_verification": "MISMATCH"},
    {"reconciliation": {"asset_to_certificate": "NOT_RUN"}},
    {"relationship_refs": ["other-event"]},
])
def test_append_key_is_bound_to_the_complete_operation(tmp_path, change):
    store = EventStore.create(tmp_path / "events.db", "node")
    first = arrival(store, "delivery")
    request = {
        "arrival_id": first["event_id"], "event_type": "review",
        "idempotency_key": token("review"), "changes": {"review": "INVESTIGATING"},
        "evidence_refs": [], "note": "Recorded", "occurred_at": WHEN,
    }
    store.append_event(**request)
    before = store.page()
    with pytest.raises(ValueError, match="different operation"):
        store.append_event(**(request | change))
    assert store.page() == before


def test_keys_are_mandatory_and_unique_across_arrivals_and_appends(tmp_path):
    store = EventStore.create(tmp_path / "events.db", "node")
    first = arrival(store, "delivery")
    kwargs = {"changes": {}, "evidence_refs": [], "note": "Recorded", "occurred_at": WHEN}
    with pytest.raises(TypeError, match="idempotency_key"):
        store.append_event(first["event_id"], "review", **kwargs)
    with pytest.raises(ValueError, match="protected"):
        store.append_event(first["event_id"], "review", idempotency_key="invalid", **kwargs)
    with pytest.raises(ValueError, match="different operation"):
        store.append_event(first["event_id"], "review", idempotency_key=token("delivery"), **kwargs)
    store.append_event(first["event_id"], "review", idempotency_key=token("review"), **kwargs)
    with pytest.raises(ValueError, match="different arrival"):
        arrival(store, "review")


def test_concurrent_append_retries_and_uncertain_response(tmp_path):
    path = tmp_path / "events.db"
    store = EventStore.create(path, "node")
    first = arrival(store, "delivery")
    request = {
        "arrival_id": first["event_id"], "event_type": "review",
        "idempotency_key": token("review"), "changes": {"review": "INVESTIGATING"},
        "evidence_refs": [], "note": "Recorded", "occurred_at": WHEN,
    }
    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(lambda _: EventStore(path).append_event(**request), range(8)))
    assert all(result == results[0] for result in results)
    assert len(store.page()) == 2
    uncertain = request | {"idempotency_key": token("uncertain"), "note": "Response lost"}
    def interrupted_response():
        store.append_event(**uncertain)
        raise TimeoutError("response lost after commit")
    with pytest.raises(TimeoutError):
        interrupted_response()
    recovered = EventStore(path).append_event(**uncertain)
    assert recovered == store.page()[-1]
    assert recovered["sequence"] == 3
    assert len(store.page()) == 3


def test_append_failure_rolls_back_before_retry(tmp_path, monkeypatch):
    store = EventStore.create(tmp_path / "events.db", "node")
    first = arrival(store, "delivery")
    request = {
        "arrival_id": first["event_id"], "event_type": "review",
        "idempotency_key": token("review"), "changes": {"review": "INVESTIGATING"},
        "evidence_refs": [], "note": "Recorded", "occurred_at": WHEN,
    }
    before = store.page()
    insert = EventStore._insert
    def fail_after_insert(*args, **kwargs):
        insert(*args, **kwargs)
        raise sqlite3.OperationalError("simulated failure")
    with monkeypatch.context() as patch:
        patch.setattr(EventStore, "_insert", staticmethod(fail_after_insert))
        with pytest.raises(sqlite3.OperationalError, match="simulated"):
            store.append_event(**request)
    assert store.page() == before
    recorded = store.append_event(**request)
    assert recorded["sequence"] == first["sequence"] + 1
    assert store.append_event(**request) == recorded


def test_append_captures_operation_before_waiting_for_connection(tmp_path, monkeypatch):
    store = EventStore.create(tmp_path / "events.db", "node")
    first = arrival(store, "delivery")
    changes = {"review": "INVESTIGATING"}
    evidence = []
    ready, proceed = Event(), Event()
    connect = store._connect
    def wait_for_caller():
        ready.set()
        if not proceed.wait(10):
            raise TimeoutError("caller did not proceed")
        return connect()
    with monkeypatch.context() as patch:
        patch.setattr(store, "_connect", wait_for_caller)
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(
                store.append_event, first["event_id"], "review", idempotency_key=token("review"),
                changes=changes, evidence_refs=evidence, note="Recorded", occurred_at=WHEN,
            )
            try:
                assert ready.wait(10)
                changes["review"] = "RESOLVED"
                evidence.append(token("later"))
            finally:
                proceed.set()
            event = future.result()
    assert event["ticker"]["dimensions"]["review"] == "INVESTIGATING"
    assert event["detail"]["evidence_refs"] == []
    assert store.append_event(
        first["event_id"], "review", idempotency_key=token("review"),
        changes={"review": "INVESTIGATING"}, evidence_refs=[], note="Recorded", occurred_at=WHEN,
    ) == event


def make_legacy_store(path):
    with sqlite3.connect(path) as db:
        db.row_factory = sqlite3.Row
        db.executescript(_SCHEMA)
        db.executemany("INSERT INTO metadata VALUES (?,?)", [
            ("schema", SCHEMA_VERSION), ("node_id", "legacy"),
        ])
        event = EventStore._insert(db, "arrival", "legacy-event", "{}", {"legacy": True}, token("legacy"))
        EventStore._insert(db, "review", "legacy-event", "{}", {"legacy": True}, None, {"note": "prior review"})
        db.execute("INSERT INTO consumer_receipts VALUES (?,?)", ("worker", event["event_id"]))
        db.execute("CREATE TABLE projection (id TEXT PRIMARY KEY, value TEXT)")
        db.execute("INSERT INTO projection VALUES ('one', 'original')")
    return event


def backup_database(source_path, backup_path):
    with closing(sqlite3.connect(source_path)) as source_db, closing(sqlite3.connect(backup_path)) as backup_db:
        source_db.backup(backup_db)


def test_legacy_migration_preserves_rows_and_backwards_compatible_schema(tmp_path):
    path, backup = tmp_path / "legacy.db", tmp_path / "backup.db"
    old_event = make_legacy_store(path)
    backup_database(path, backup)
    with sqlite3.connect(path) as db:
        before = db.execute("SELECT * FROM events ORDER BY seq").fetchall()
        receipts = db.execute("SELECT * FROM consumer_receipts").fetchall()
        projection = db.execute("SELECT * FROM projection").fetchall()
    with pytest.raises(ValueError, match="migrate_v1"):
        EventStore(path)
    with pytest.raises(ValueError, match="separate file"):
        EventStore.migrate_v1(path, backup_path=path)
    store = EventStore.migrate_v1(path, backup_path=backup)
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT * FROM events ORDER BY seq").fetchall() == before
        assert db.execute("SELECT * FROM consumer_receipts").fetchall() == receipts
        assert db.execute("SELECT * FROM projection").fetchall() == projection
        assert db.execute("SELECT value FROM metadata WHERE key='schema'").fetchone()[0] == SCHEMA_VERSION
        assert db.execute("SELECT value FROM metadata WHERE key='integrity_revision'").fetchone()[0] == "2"
        row = before[0]
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            db.execute("INSERT OR REPLACE INTO events VALUES (?,?,?,?,?,?,?)", (
                None, row[1], row[2], row[3], token("other-key"), row[5], "changed",
            ))
        assert db.execute("SELECT * FROM events ORDER BY seq").fetchall() == before
    assert store.page()[0] == old_event
    assert EventStore.migrate_v1(path, backup_path=backup).page()[0] == old_event
    assert store.page()[1]["type"] == "review"
    assert arrival(store, "new", content=None)["sequence"] == old_event["sequence"] + 2


def test_migration_rejects_mismatched_backup_and_rolls_back_failed_install(tmp_path, monkeypatch):
    path, backup = tmp_path / "legacy.db", tmp_path / "backup.db"
    make_legacy_store(path)
    backup_database(path, backup)
    with sqlite3.connect(backup) as db:
        db.execute("UPDATE metadata SET value='wrong' WHERE key='node_id'")
    with pytest.raises(ValueError, match="backup does not match"):
        EventStore.migrate_v1(path, backup_path=backup)
    with sqlite3.connect(backup) as db:
        db.execute("UPDATE metadata SET value='legacy' WHERE key='node_id'")
        db.execute("UPDATE projection SET value='changed'")
    with pytest.raises(ValueError, match="backup does not match"):
        EventStore.migrate_v1(path, backup_path=backup)
    with sqlite3.connect(backup) as db:
        db.execute("UPDATE projection SET value='original'")
    from core.arrival import store as store_module
    install = store_module._install_guard
    def fail_after_guard(db):
        install(db)
        raise sqlite3.OperationalError("simulated migration failure")
    with monkeypatch.context() as patch:
        patch.setattr(store_module, "_install_guard", fail_after_guard)
        with pytest.raises(sqlite3.OperationalError, match="migration failure"):
            EventStore.migrate_v1(path, backup_path=backup)
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM events").fetchone()[0] == 2
        assert db.execute("SELECT 1 FROM sqlite_master WHERE name='events_no_replace'").fetchone() is None
        assert db.execute("SELECT 1 FROM metadata WHERE key='integrity_revision'").fetchone() is None
    assert EventStore.migrate_v1(path, backup_path=backup).page()[0]["event_id"] == "legacy-event"


def test_missing_or_changed_integrity_guards_fail_closed(tmp_path):
    path = tmp_path / "events.db"
    EventStore.create(path, "node")
    with sqlite3.connect(path) as db:
        db.execute("DROP TRIGGER events_no_replace")
        db.execute("CREATE TRIGGER events_no_replace BEFORE INSERT ON events BEGIN SELECT 1; END")
    with pytest.raises(ValueError, match="events_no_replace"):
        EventStore(path)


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
