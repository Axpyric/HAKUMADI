from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping


class RejectedCompatibilityRecord(ValueError):
    """Raised when a legacy record is ambiguous or unsupported."""


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def adapter_source_ref(path: str | Path | None) -> dict[str, Any] | None:
    if path is None:
        return None
    source = Path(path)
    if not source.is_file():
        return {"path": str(source), "file_hash": None, "status": "missing"}
    return {
        "path": str(source),
        "file_hash": sha256_file(source),
        "status": "preserved",
    }


def v01_asset_adapter(asset: Mapping[str, Any], legacy_receipt_path: str | Path | None = None) -> dict[str, Any]:
    raw_hash = asset.get("sha256")
    if not isinstance(raw_hash, str) or not raw_hash:
        raise RejectedCompatibilityRecord("v0.1 asset has no SHA-256 raw hash")
    if not raw_hash.startswith("sha256:"):
        raw_hash = "sha256:" + raw_hash

    return {
        "canonical_record_version": "hakumadi-asset-record/1",
        "asset_id": asset["asset_id"],
        "asset": {
            "raw_hash": {
                "algorithm": "SHA-256",
                "value": raw_hash,
                "subject": "exact original file bytes",
                "verification": "pending",
            },
            "byte_length": asset.get("size_bytes"),
            "filename": asset.get("filename"),
            "media_type": asset.get("media_type"),
            "originals": [],
        },
        "identity_claims": [
            {
                "claim_type": "local_signing_key",
                "value": None,
                "status": "unresolved",
                "evidence_ref": str(legacy_receipt_path) if legacy_receipt_path else None,
            }
        ],
        "creative_analysis": {
            "five_block": None,
            "observations": [],
            "snippets": [],
        },
        "provenance": {
            "intake_timestamp": asset.get("created_at"),
            "producer": {"name": "hakumadi-v0.1", "version": "0.1"},
            "source_refs": [adapter_source_ref(legacy_receipt_path)],
        },
        "revisions": [],
        "external_refs": [],
        "legacy_records": [
            {
                "system": "hakumadi-v0.1",
                "asset_id": asset["asset_id"],
                "payload": dict(asset),
                "receipt_ref": adapter_source_ref(legacy_receipt_path),
            }
        ],
        "integrity": {
            "canonicalization_profile": "proposed-hakumadi-sorted-json/1",
            "record_hash": None,
            "signatures": [],
        },
    }


def horizon_manifest_adapter(
    manifest: Mapping[str, Any],
    *,
    source_path: str | Path | None = None,
    signature_profile: str = "horizon-unspecified",
) -> dict[str, Any]:
    protocol_version = manifest.get("protocol_version")
    schema = manifest.get("schema")
    if protocol_version not in ("1.0", "0.1.0") and schema != "hakumadi-fingerprint-record-1":
        raise RejectedCompatibilityRecord(
            f"Unsupported or ambiguous Horizon protocol version: {protocol_version!r}"
        )

    legacy = {
        "system": "horizon",
        "protocol_version": protocol_version,
        "schema": schema,
        "payload": dict(manifest),
        "source_ref": adapter_source_ref(source_path),
        "signature_profile": signature_profile,
        "signature_payload": "preserve-exact; not reconstructed",
    }
    return {
        "canonical_record_version": "hakumadi-asset-record/1",
        "asset_id": manifest.get("asset_id"),
        "asset": {"raw_hash": None, "byte_length": None, "filename": None, "media_type": None, "originals": []},
        "identity_claims": [
            {
                "claim_type": "horizon_creator_id",
                "value": manifest.get("creator_id"),
                "status": "unresolved",
                "evidence_ref": adapter_source_ref(source_path),
            }
        ],
        "creative_analysis": {"five_block": None, "observations": [], "snippets": []},
        "provenance": {
            "intake_timestamp": None,
            "producer": {"name": "horizon", "version": str(protocol_version or "unknown")},
            "source_refs": [adapter_source_ref(source_path)],
        },
        "revisions": manifest.get("revision_chain", []),
        "external_refs": [],
        "legacy_records": [legacy],
        "integrity": {
            "canonicalization_profile": "horizon-source-profile-preserved",
            "record_hash": None,
            "signatures": [],
        },
    }


def worker_five_block_adapter(
    payload: Mapping[str, Any],
    *,
    source_path: str | Path | None = None,
) -> dict[str, Any]:
    schema = payload.get("hakumadi_schema") or payload.get("schema_version") or "unknown"
    raw_blocks = payload.get("blocks")
    if isinstance(raw_blocks, Mapping):
        blocks = raw_blocks
    else:
        blocks = payload

    def find(*names: str) -> Any:
        for name in names:
            if name in blocks:
                return blocks[name]
        return None

    source_blocks = {
        "sound": find("block_1_sound_node", "block_1_sound"),
        "soundscape": find("block_2_soundscope_node", "block_2_soundscape_node", "block_2_sound_dna"),
        "delivery": find("block_3_delivery_node", "block_3_delivery"),
        "lore": find("block_4_lore_node", "block_4_lore"),
        "memory_dna": find("block_5_memory_dna_node"),
    }

    legacy_attribution = find("block_5_attribution")
    delivery = source_blocks["delivery"]
    evidence_type = "unknown"
    if isinstance(delivery, Mapping):
        source = delivery.get("source")
        evidence_type = "creator_assertion" if source in ("title_inference + metadata", "title_inference") else "unknown"

    return {
        "canonical_record_version": "hakumadi-asset-record/1",
        "asset": {"raw_hash": None, "byte_length": None, "filename": payload.get("song_name"), "media_type": None, "originals": []},
        "creative_analysis": {
            "five_block": {
                "schema": schema,
                "source_ref": adapter_source_ref(source_path),
                "mapping_profile": "hakumadi-five-block-map/1-draft",
                "blocks": source_blocks,
                "delivery_evidence_type": evidence_type,
                "legacy_attribution": legacy_attribution,
            },
            "observations": [],
            "snippets": [],
        },
        "legacy_records": [
            {
                "system": "workerbuilder",
                "schema": schema,
                "payload": dict(payload),
                "source_ref": adapter_source_ref(source_path),
            }
        ],
    }


def cadence_feature_adapter(features: Mapping[str, Any], *, source_path: str | Path | None = None) -> dict[str, Any]:
    analyzer_version = str(features.get("analyzer_version", "unknown"))
    audio = features.get("audio")
    if not isinstance(audio, Mapping):
        raise RejectedCompatibilityRecord("cadence features have no audio object")

    if analyzer_version.startswith("0.3"):
        bpm_value = audio.get("bpm_estimate")
        bpm_shape = "bpm_estimate_scalar"
    elif analyzer_version.startswith("0.4"):
        bpm_value = audio.get("bpm")
        bpm_shape = "bpm_object"
    else:
        bpm_value = audio.get("bpm")
        bpm_shape = "unknown"

    return {
        "producer": {"name": "cadence_feature_extractor", "version": analyzer_version},
        "bpm_shape": bpm_shape,
        "observations": [
            {
                "field": "audio.full_duration_seconds",
                "value": audio.get("full_duration_seconds"),
                "unit": "seconds",
                "evidence_type": "measured",
                "producer": {"name": "cadence_feature_extractor", "version": analyzer_version},
                "source_ref": adapter_source_ref(source_path),
            },
            {
                "field": "audio.bpm",
                "value": bpm_value,
                "unit": "beats_per_minute",
                "evidence_type": "measured",
                "producer": {"name": "cadence_feature_extractor", "version": analyzer_version},
                "source_ref": adapter_source_ref(source_path),
            },
        ],
    }


def losscents_artifact_adapter(
    artifact: Mapping[str, Any],
    *,
    source_path: str | Path | None = None,
) -> dict[str, Any]:
    artifact_id = artifact.get("artifact")
    lineage = artifact.get("lineage")
    integrity = artifact.get("integrity")
    if not isinstance(artifact_id, Mapping) or not isinstance(integrity, Mapping):
        raise RejectedCompatibilityRecord("losscents artifact is missing artifact or integrity object")

    return {
        "snippet": {
            "snippet_id": artifact_id.get("id"),
            "collection_id": artifact_id.get("collection"),
            "snippet_hash": artifact.get("content", {}).get("hash"),
            "source": lineage,
            "artifact_hash": integrity.get("artifact_hash"),
            "artifact_hash_status": "integrity_hash_not_signature",
        },
        "legacy_records": [
            {
                "system": "losscents",
                "payload": dict(artifact),
                "source_ref": adapter_source_ref(source_path),
            }
        ],
    }
