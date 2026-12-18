from __future__ import annotations
import json
from typing import Any


def canonical_bytes(value: Any) -> bytes:
    """Stable UTF-8 JSON encoding for signing and hashing protocol records."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
