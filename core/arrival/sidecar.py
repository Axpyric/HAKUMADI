from __future__ import annotations

import hashlib
import re
from typing import Any, Mapping

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from protocol.canonical_record.canonical_json import canonical_bytes
from security.signing.ed25519 import public_key_b64, sign_bytes, verify_bytes

SCHEMA = "hakumadi-arrival-sidecar/1"
PROFILE = "hakumadi-arrival-sidecar-json/1"
DOMAIN = b"HAKUMADI-ARRIVAL-SIDECAR/1\0"
_DIGEST = re.compile(r"[0-9a-f]{64}\Z")


def key_id(public: Ed25519PublicKey) -> str:
    raw = public.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def _validate_payload(payload: Mapping[str, Any]) -> None:
    required = {
        "schema", "canonicalization_profile", "verification_scope", "asset_id",
        "arrival_event_id", "original_sha256", "original_byte_length", "manifest_sha256",
        "signing_key_id", "signing_public_key",
    }
    if set(payload) != required or payload["schema"] != SCHEMA or payload["canonicalization_profile"] != PROFILE:
        raise ValueError("unsupported sidecar schema or fields")
    if payload["verification_scope"] != "signature_over_references":
        raise ValueError("unsupported verification scope")
    for field in ("asset_id", "arrival_event_id", "signing_public_key"):
        if not isinstance(payload[field], str) or not payload[field]:
            raise ValueError(f"{field} is required")
    for field in ("original_sha256", "manifest_sha256"):
        value = payload[field]
        if field == "manifest_sha256" and value is None:
            continue
        if not isinstance(value, str) or not _DIGEST.fullmatch(value):
            raise ValueError(f"{field} must be a lowercase SHA-256 digest")
    if type(payload["original_byte_length"]) is not int or payload["original_byte_length"] < 0:
        raise ValueError("original_byte_length must be a non-negative integer")
    if not isinstance(payload["signing_key_id"], str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", payload["signing_key_id"]):
        raise ValueError("invalid signing key ID")


def build_sidecar(
    *, asset_id: str, arrival_event_id: str, original_sha256: str,
    original_byte_length: int, signer: Ed25519PrivateKey, manifest_sha256: str | None = None,
) -> dict[str, Any]:
    if not isinstance(signer, Ed25519PrivateKey):
        raise TypeError("signer must be an Ed25519 private key")
    public = signer.public_key()
    payload = {
        "schema": SCHEMA, "canonicalization_profile": PROFILE,
        "verification_scope": "signature_over_references",
        "asset_id": asset_id, "arrival_event_id": arrival_event_id,
        "original_sha256": original_sha256, "original_byte_length": original_byte_length,
        "manifest_sha256": manifest_sha256, "signing_key_id": key_id(public),
        "signing_public_key": public_key_b64(public),
    }
    _validate_payload(payload)
    return {
        "payload": payload,
        "signature": {"algorithm": "Ed25519", "value": sign_bytes(signer, DOMAIN + canonical_bytes(payload))},
    }


def verify_sidecar(sidecar: Any, trusted_keys: Mapping[str, str]) -> dict[str, Any]:
    """Verify offline; trusted_keys maps key IDs to base64 raw public keys."""
    if not isinstance(sidecar, dict) or set(sidecar) != {"payload", "signature"}:
        return {"status": "MALFORMED"}
    payload, signature = sidecar["payload"], sidecar["signature"]
    if not isinstance(payload, dict) or not isinstance(signature, dict):
        return {"status": "MALFORMED"}
    try:
        _validate_payload(payload)
        if set(signature) != {"algorithm", "value"} or signature["algorithm"] != "Ed25519":
            return {"status": "MALFORMED"}
        if not isinstance(signature["value"], str):
            return {"status": "MALFORMED"}
        import base64
        raw = base64.b64decode(payload["signing_public_key"], validate=True)
        if len(base64.b64decode(signature["value"], validate=True)) != 64:
            return {"status": "MALFORMED"}
        public = Ed25519PublicKey.from_public_bytes(raw)
        if key_id(public) != payload["signing_key_id"]:
            return {"status": "MALFORMED"}
    except (ValueError, TypeError):
        return {"status": "MALFORMED"}
    valid = verify_bytes(payload["signing_public_key"], signature["value"], DOMAIN + canonical_bytes(payload))
    if not valid:
        return {"status": "INVALID", "signature_valid": False}
    trusted = trusted_keys.get(payload["signing_key_id"])
    if trusted is None:
        return {"status": "UNKNOWN_KEY", "signature_valid": True}
    if trusted != payload["signing_public_key"]:
        return {"status": "INVALID", "signature_valid": True, "reason": "trusted key does not match key ID"}
    return {"status": "VALID", "signature_valid": True}


def export_sidecar(sidecar: Mapping[str, Any]) -> bytes:
    """Return portable bytes; caller controls safe publication and retention."""
    return canonical_bytes(sidecar)


def verify_references(
    sidecar: Mapping[str, Any], *, original: bytes | None = None, manifest: bytes | None = None,
) -> dict[str, str]:
    """Compare supplied bytes, independently of signature and key trust."""
    payload = sidecar.get("payload")
    if not isinstance(payload, dict):
        raise ValueError("malformed sidecar payload")
    _validate_payload(payload)
    if original is not None and not isinstance(original, bytes):
        raise TypeError("original must be bytes")
    if manifest is not None and not isinstance(manifest, bytes):
        raise TypeError("manifest must be bytes")
    asset_status = "NOT_CHECKED"
    if original is not None:
        asset_status = (
            "MATCH" if len(original) == payload["original_byte_length"]
            and hashlib.sha256(original).hexdigest() == payload["original_sha256"] else "MISMATCH"
        )
    manifest_status = "NOT_REFERENCED" if payload["manifest_sha256"] is None else "NOT_CHECKED"
    if manifest is not None and payload["manifest_sha256"] is not None:
        manifest_status = "MATCH" if hashlib.sha256(manifest).hexdigest() == payload["manifest_sha256"] else "MISMATCH"
    return {"original": asset_status, "manifest": manifest_status}
