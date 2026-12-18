from __future__ import annotations
from datetime import datetime, timezone
from typing import Any
from protocol.manifest.schema import PROTOCOL_VERSION


def build_attestation(asset: dict[str, Any], signer_public_key: str) -> dict[str, Any]:
    return {
        "protocol": PROTOCOL_VERSION,
        "type": "org.hakumadi.asset-attestation",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "issuer_public_key": signer_public_key,
        "subject": {
            "asset_id": asset["asset_id"],
            "sha256": asset["sha256"],
            "filename": asset["filename"],
            "size_bytes": asset["size_bytes"],
            "media_type": asset["media_type"],
        },
        "claims": {
            "hash_algorithm": "SHA-256",
            "original_preserved": True,
            "watermark_status": "UNKNOWN",
            "ownership_status": "NOT_ASSESSED",
        },
    }
