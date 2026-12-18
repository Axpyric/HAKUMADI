from __future__ import annotations

import copy
import hashlib
from typing import Any, Mapping

from protocol.canonical_record.canonical_json import canonical_bytes


SUPPORTED_PROFILES = {
    "proposed-hakumadi-sorted-json/1",
}


def canonical_record_hash(record: Mapping[str, Any], profile: str) -> str:
    """Return a hash only for an explicitly selected canonicalization profile."""
    if profile not in SUPPORTED_PROFILES:
        raise ValueError(f"Unsupported canonical record profile: {profile}")
    unsigned = copy.deepcopy(dict(record))
    integrity = unsigned.get("integrity")
    if isinstance(integrity, dict):
        integrity.pop("record_hash", None)
        integrity.pop("signatures", None)
    return "sha256:" + hashlib.sha256(canonical_bytes(unsigned)).hexdigest()


def with_canonical_record_hash(record: Mapping[str, Any], profile: str) -> dict[str, Any]:
    projected = copy.deepcopy(dict(record))
    integrity = projected.setdefault("integrity", {})
    integrity["canonicalization_profile"] = profile
    integrity["record_hash"] = canonical_record_hash(projected, profile)
    return projected
