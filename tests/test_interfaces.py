from __future__ import annotations

import json

import pytest

from core.application.service import HAKUMADIService


def test_fingerprint_and_inspect_are_read_only(tmp_path):
    source = tmp_path / "source.txt"
    source.write_text("original", encoding="utf-8")
    before = source.read_bytes()
    home = tmp_path / "runtime"

    service = HAKUMADIService(home, allowed_roots=[tmp_path])
    fingerprint = service.fingerprint(source)
    metadata = service.inspect(source)

    assert len(fingerprint["sha256"]) == 64
    assert fingerprint["bytes"] == len(before)
    assert metadata["filename"] == "source.txt"
    assert source.read_bytes() == before
    assert not home.exists()


def test_ingest_and_verify_share_existing_core(tmp_path):
    source = tmp_path / "source.txt"
    source.write_text("asset bytes", encoding="utf-8")
    home = tmp_path / "runtime"
    service = HAKUMADIService(home, allowed_roots=[tmp_path])

    result = service.ingest(source)
    assert result["status"] == "SUCCESS"
    assert service.verify_receipt(result["receipt_path"])["valid"] is True
    assert service.verify_asset(source, result["receipt_path"])["valid"] is True

    source.write_text("changed bytes", encoding="utf-8")
    assert service.verify_asset(source, result["receipt_path"])["valid"] is False


def test_path_guard_rejects_outside_root(tmp_path):
    allowed = tmp_path / "allowed"
    denied = tmp_path / "denied"
    allowed.mkdir()
    denied.mkdir()
    source = denied / "private.txt"
    source.write_text("private", encoding="utf-8")

    service = HAKUMADIService(tmp_path / "runtime", allowed_roots=[allowed])
    with pytest.raises(PermissionError):
        service.fingerprint(source)


def test_status_does_not_initialize_registry_or_expose_key_material(tmp_path):
    home = tmp_path / "runtime"
    result = HAKUMADIService(home).status()
    encoded = json.dumps(result).lower()
    assert "private_key" not in encoded
    assert not home.exists()
