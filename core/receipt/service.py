from __future__ import annotations
import json
from pathlib import Path
from protocol.canonical_record.canonical_json import canonical_bytes
from security.signing.ed25519 import load_or_create_keypair, public_key_b64, sign_bytes, verify_bytes
from protocol.attestation.create import build_attestation
from core.fingerprint.sha256 import sha256_file


def create_receipt(asset: dict, key_path: str | Path, receipt_path: str | Path) -> dict:
    private, public = load_or_create_keypair(key_path)
    attestation = build_attestation(asset, public_key_b64(public))
    signature = sign_bytes(private, canonical_bytes(attestation))
    receipt = {
        "receipt_version": "1",
        "envelope_type": "org.hakumadi.signed-envelope",
        "attestation": attestation,
        "signature": {"algorithm": "Ed25519", "value": signature},
    }
    path = Path(receipt_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return receipt


def verify_receipt(receipt_path: str | Path) -> dict:
    try:
        receipt = json.loads(Path(receipt_path).read_text(encoding="utf-8"))
        attestation = receipt["attestation"]
        signature = receipt["signature"]
        if receipt.get("receipt_version") != "1" or signature.get("algorithm") != "Ed25519":
            return {"valid": False, "reason": "Unsupported receipt or signature version"}
        valid = verify_bytes(attestation["issuer_public_key"], signature["value"], canonical_bytes(attestation))
        return {"valid": valid, "reason": "Signature valid" if valid else "Signature verification failed", "asset_sha256": attestation["subject"]["sha256"]}
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        return {"valid": False, "reason": f"Malformed or unreadable receipt: {exc}"}


def verify_asset_against_receipt(asset_path: str | Path, receipt_path: str | Path) -> dict:
    result = verify_receipt(receipt_path)
    if not result["valid"]:
        return result
    actual = sha256_file(asset_path)
    expected = result["asset_sha256"]
    return {"valid": actual == expected, "reason": "Asset hash matches signed receipt" if actual == expected else "Asset hash does not match signed receipt", "expected_sha256": expected, "actual_sha256": actual}
