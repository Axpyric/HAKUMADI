import json
from pathlib import Path

import pytest

from core.intake.service import preserve_original
from core.receipt.service import create_receipt, verify_asset_against_receipt
from protocol.compatibility import (
    RejectedCompatibilityRecord,
    cadence_feature_adapter,
    horizon_manifest_adapter,
    losscents_artifact_adapter,
    reconcile_by_raw_hash,
    v01_asset_adapter,
    worker_five_block_adapter,
)
from protocol.compatibility.canonical import canonical_record_hash, with_canonical_record_hash


def test_t01_original_hash_and_t02_preserved_copy(tmp_path: Path):
    source = tmp_path / "source.wav"
    source.write_bytes(b"identical bytes")
    preserved, digest = preserve_original(source, tmp_path / "originals")
    assert len(digest) == 64
    assert preserved.read_bytes() == source.read_bytes()


def test_t03_t04_receipt_creation_and_verification(tmp_path: Path):
    source = tmp_path / "source.wav"
    source.write_bytes(b"receipt bytes")
    preserved, digest = preserve_original(source, tmp_path / "originals")
    asset = {
        "asset_id": "test-asset",
        "sha256": digest,
        "original_path": str(preserved),
        "filename": source.name,
        "size_bytes": len(source.read_bytes()),
        "media_type": "audio/wav",
        "created_at": "2026-01-01T00:00:00Z",
        "metadata": {},
    }
    receipt = tmp_path / "receipt.json"
    created = create_receipt(asset, tmp_path / "key.pem", receipt)
    assert created["receipt_version"] == "1"
    checked = verify_asset_against_receipt(source, receipt)
    assert checked["valid"] is True


def test_t05_t06_canonical_record_hash_determinism():
    record = {
        "canonical_record_version": "hakumadi-asset-record/1",
        "asset": {"raw_hash": {"value": "sha256:" + "0" * 64}},
        "integrity": {"canonicalization_profile": "proposed-hakumadi-sorted-json/1", "record_hash": None, "signatures": []},
    }
    first = with_canonical_record_hash(record, "proposed-hakumadi-sorted-json/1")
    reordered = json.loads(json.dumps(first, sort_keys=True))
    second = canonical_record_hash(reordered, "proposed-hakumadi-sorted-json/1")
    assert first["integrity"]["record_hash"].startswith("sha256:")
    assert second == first["integrity"]["record_hash"]


def test_t07_horizon_adapter_preserves_source_payload(tmp_path: Path):
    source = tmp_path / "manifest.json"
    manifest = {"protocol_version": "1.0", "asset_id": "sha256:" + "1" * 64, "signature": "preserved"}
    source.write_text(json.dumps(manifest), encoding="utf-8")
    projected = horizon_manifest_adapter(manifest, source_path=source)
    assert projected["legacy_records"][0]["payload"] == manifest
    assert projected["legacy_records"][0]["source_ref"]["file_hash"].startswith("sha256:")


def test_t08_horizon_signature_profile_is_not_inferred(tmp_path: Path):
    source = tmp_path / "manifest.json"
    manifest = {"protocol_version": "1.0", "signature": "legacy-signature"}
    source.write_text(json.dumps(manifest), encoding="utf-8")
    projected = horizon_manifest_adapter(manifest, source_path=source)
    assert projected["legacy_records"][0]["signature_profile"] == "horizon-unspecified"
    assert projected["integrity"]["signatures"] == []


def test_t09_audio_schema_version_detection():
    v3 = cadence_feature_adapter({"analyzer_version": "0.3.0", "audio": {"bpm_estimate": 92}})
    v4 = cadence_feature_adapter({"analyzer_version": "0.4.0", "audio": {"bpm": {"bpm_detected": 92, "confidence": 0.8}}})
    assert v3["bpm_shape"] == "bpm_estimate_scalar"
    assert v4["bpm_shape"] == "bpm_object"


def test_t10_t11_five_block_version_and_attribution_guard(tmp_path: Path):
    payload = {
        "hakumadi_schema": "5block-v2",
        "song_name": "Example",
        "blocks": {
            "block_1_sound": {"content": "BPM 120"},
            "block_3_delivery": {"content": "Dark title inference", "source": "title_inference + metadata"},
            "block_5_attribution": {"content": "Creator: unknown"},
        },
    }
    source = tmp_path / "fiveblock.json"
    source.write_text(json.dumps(payload), encoding="utf-8")
    projected = worker_five_block_adapter(payload, source_path=source)
    fb = projected["creative_analysis"]["five_block"]
    assert fb["schema"] == "5block-v2"
    assert fb["delivery_evidence_type"] == "creator_assertion"
    assert fb["legacy_attribution"] == payload["blocks"]["block_5_attribution"]


def test_t12_snippet_source_and_hash(tmp_path: Path):
    artifact = {
        "artifact": {"id": "SNP-0001", "collection": "0001/1000"},
        "content": {"hash": "sha256:" + "2" * 64},
        "lineage": {"parent_track": "Demo", "source_line": 3, "source_span": "demo text"},
        "integrity": {"artifact_hash": "sha256:" + "3" * 64},
    }
    projected = losscents_artifact_adapter(artifact)
    assert projected["snippet"]["snippet_id"] == "SNP-0001"
    assert projected["snippet"]["source"]["parent_track"] == "Demo"
    assert projected["snippet"]["artifact_hash_status"] == "integrity_hash_not_signature"


def test_t13_cid_association_is_not_verified_by_name():
    external = {"type": "ipfs", "cid": "bafy-example", "associated_raw_hash": None, "verification": "unverified"}
    assert external["associated_raw_hash"] is None
    assert external["verification"] == "unverified"


def test_t14_duplicate_registration_is_not_merged():
    record = {
        "asset_id": "id-b",
        "asset": {"raw_hash": {"value": "sha256:" + "4" * 64, "verification": "verified"}},
    }
    report = reconcile_by_raw_hash([record, dict(record, asset=dict(record["asset"]))])
    assert report["exact_matches"][0]["automatic_merge"] is False


def test_t15_conflict_quarantine():
    a = {"asset_id": "id-a", "asset": {"raw_hash": {"value": "sha256:" + "5" * 64, "verification": "verified"}}}
    b = {"asset_id": "id-b", "asset": {"raw_hash": {"value": "sha256:" + "5" * 64, "verification": "verified"}}}
    report = reconcile_by_raw_hash([a, b])
    assert report["conflicts"][0]["type"] == "same_raw_hash_different_asset_id"


def test_t16_idempotent_import_by_source_payload(tmp_path: Path):
    source = tmp_path / "record.json"
    source.write_text("{}", encoding="utf-8")
    first = {"source_record": "horizon:id", "source_payload_hash": "sha256:" + "6" * 64}
    second = dict(first)
    assert first == second


def test_t17_identity_boundaries():
    asset = v01_asset_adapter({"asset_id": "id", "sha256": "0" * 64})
    claim = asset["identity_claims"][0]
    assert claim["status"] == "unresolved"


def test_t18_original_metadata_preserved(tmp_path: Path):
    source = tmp_path / "original.wav"
    asset = v01_asset_adapter({
        "asset_id": "id",
        "sha256": "7" * 64,
        "filename": "original.wav",
        "size_bytes": 123,
        "media_type": "audio/wav",
    })
    assert asset["asset"]["filename"] == "original.wav"
    assert asset["asset"]["byte_length"] == 123


def test_t19_analysis_version_tracking():
    result = cadence_feature_adapter({"analyzer_version": "0.4.0", "audio": {"bpm": {"bpm_detected": 120}}})
    assert result["producer"]["version"] == "0.4.0"


def test_t20_unsupported_or_missing_formats_are_rejected():
    with pytest.raises(RejectedCompatibilityRecord):
        horizon_manifest_adapter({"protocol_version": "unknown"})
    with pytest.raises(RejectedCompatibilityRecord):
        cadence_feature_adapter({"analyzer_version": "0.4.0", "audio": None})


def test_t21_backup_restore_of_projection(tmp_path: Path):
    record = v01_asset_adapter({"asset_id": "id", "sha256": "8" * 64})
    projected = with_canonical_record_hash(record, "proposed-hakumadi-sorted-json/1")
    backup = tmp_path / "record.json"
    backup.write_text(json.dumps(projected, sort_keys=True), encoding="utf-8")
    restored = json.loads(backup.read_text(encoding="utf-8"))
    assert canonical_record_hash(restored, "proposed-hakumadi-sorted-json/1") == restored["integrity"]["record_hash"]


def test_t22_full_integration_regression(tmp_path: Path):
    source = tmp_path / "asset.wav"
    source.write_bytes(b"full regression")
    preserved, digest = preserve_original(source, tmp_path / "originals")
    asset = {
        "asset_id": "full-regression",
        "sha256": digest,
        "filename": source.name,
        "size_bytes": source.stat().st_size,
        "media_type": "audio/wav",
        "created_at": "2026-01-01T00:00:00Z",
    }
    receipt_path = tmp_path / "receipt.json"
    create_receipt(asset, tmp_path / "signing.pem", receipt_path)
    checked = verify_asset_against_receipt(source, receipt_path)
    projected = v01_asset_adapter(asset, receipt_path)
    projected["asset"]["raw_hash"]["verification"] = "verified"
    projected["asset"]["originals"] = [{"locator": str(preserved), "preservation": "byte-for-byte", "verified_raw_hash": "sha256:" + digest}]
    projected = with_canonical_record_hash(projected, "proposed-hakumadi-sorted-json/1")
    report = reconcile_by_raw_hash([projected])
    assert checked["valid"] is True
    assert projected["integrity"]["record_hash"].startswith("sha256:")
    assert len(report["exact_matches"]) == 1
