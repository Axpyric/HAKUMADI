from __future__ import annotations

from typing import Iterable, Mapping, Any


def reconcile_by_raw_hash(records: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Read-only grouping by verified raw-content SHA-256."""
    groups: dict[str, list[Mapping[str, Any]]] = {}
    unverified: list[Mapping[str, Any]] = []

    for record in records:
        asset = record.get("asset", {})
        raw = asset.get("raw_hash")
        value = raw.get("value") if isinstance(raw, Mapping) else None
        status = raw.get("verification") if isinstance(raw, Mapping) else None
        if isinstance(value, str) and status == "verified":
            groups.setdefault(value, []).append(record)
        else:
            unverified.append(record)

    matches = []
    conflicts = []
    for raw_hash, members in groups.items():
        asset_ids = sorted(
            {str(record.get("asset_id")) for record in members if record.get("asset_id") is not None}
        )
        if len(asset_ids) > 1:
            conflicts.append(
                {
                    "type": "same_raw_hash_different_asset_id",
                    "raw_hash": raw_hash,
                    "asset_ids": asset_ids,
                    "disposition": "preserve_and_review",
                }
            )
        if len(members) >= 1:
            matches.append(
                {
                    "type": "exact_raw_hash",
                    "raw_hash": raw_hash,
                    "asset_ids": asset_ids,
                    "record_count": len(members),
                    "automatic_merge": False,
                }
            )

    return {
        "state": "read_only_reconciliation",
        "exact_matches": matches,
        "conflicts": conflicts,
        "unverified_records": unverified,
    }
