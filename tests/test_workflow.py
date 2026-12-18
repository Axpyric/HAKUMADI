import json
from pathlib import Path
from core.provenance.workflow import ProvenanceWorkflow
from core.receipt.service import verify_receipt, verify_asset_against_receipt
from core.fingerprint.sha256 import sha256_file


def test_ingest_preserves_original_and_creates_signed_receipt(tmp_path: Path):
    source = tmp_path / "demo.wav"
    source.write_bytes(b"fake audio bytes for deterministic test")
    before = source.read_bytes()
    result = ProvenanceWorkflow(tmp_path / "hakumadi").ingest(source)
    asset = result["asset"]
    preserved = Path(asset["original_path"])
    assert source.read_bytes() == before
    assert preserved.read_bytes() == before
    assert sha256_file(preserved) == asset["sha256"]
    assert verify_receipt(result["receipt_path"])["valid"] is True
    assert verify_asset_against_receipt(source, result["receipt_path"])["valid"] is True


def test_tampered_asset_fails_hash_check(tmp_path: Path):
    source = tmp_path / "demo.wav"
    source.write_bytes(b"original")
    result = ProvenanceWorkflow(tmp_path / "hakumadi").ingest(source)
    source.write_bytes(b"changed")
    check = verify_asset_against_receipt(source, result["receipt_path"])
    assert check["valid"] is False
    assert "does not match" in check["reason"]


def test_modified_receipt_fails_signature(tmp_path: Path):
    source = tmp_path / "demo.wav"
    source.write_bytes(b"original")
    result = ProvenanceWorkflow(tmp_path / "hakumadi").ingest(source)
    receipt_path = Path(result["receipt_path"])
    receipt = json.loads(receipt_path.read_text())
    receipt["attestation"]["claims"]["ownership_status"] = "VERIFIED"
    receipt_path.write_text(json.dumps(receipt))
    assert verify_receipt(receipt_path)["valid"] is False
