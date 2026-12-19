from __future__ import annotations

import json
import os
import sqlite3
from contextlib import closing
from dataclasses import asdict
from datetime import datetime, timezone
from itertools import zip_longest
from pathlib import Path
from typing import Any, Callable, Mapping
from uuid import uuid4

from core.arrival.observation import ByteObservation, SourceDescription

SCHEMA_VERSION = "hakumadi-operational-events/1"
_INTEGRITY_REVISION = "2"
_EVENT_TYPES = {"classification", "verification", "correction", "review"}
_DIMENSIONS = {
    "byte_observation": {"KNOWN", "NEW", "UNKNOWN"},
    "relationship": {"CANDIDATE_VARIANT", "CHANGED", "UNRESOLVED"},
    "review": {"UNREVIEWED", "INVESTIGATING", "RESOLVED"},
    "custody": {"PENDING", "FAILED", "UNCERTAIN"},
    "signature": {"VALID", "INVALID", "UNKNOWN_KEY", "MALFORMED", "UNVERIFIED"},
    "rights": {"UNVERIFIED"},
}
_RECONCILIATION = {"MATCH", "MISMATCH", "MISSING_CERTIFICATE", "MISSING_MANIFEST_ENTRY", "INVALID_FORMAT", "NOT_RUN"}
_PROCESSING = {"OBSERVED", "PROCESSING", "COMPLETE", "FAILED", "UNCERTAIN"}
_HASH_STATUS = {"REPORTED", "VERIFIED", "MISMATCH", "UNVERIFIED"}
_SCHEMA = """
CREATE TABLE metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE events (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT NOT NULL UNIQUE,
    arrival_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    idempotency_key TEXT UNIQUE,
    request_json TEXT NOT NULL,
    event_json TEXT NOT NULL
);
CREATE INDEX events_arrival_seq ON events(arrival_id, seq);
CREATE TABLE consumer_receipts (
    consumer TEXT NOT NULL,
    event_id TEXT NOT NULL,
    PRIMARY KEY (consumer, event_id),
    FOREIGN KEY (event_id) REFERENCES events(event_id)
);
CREATE TRIGGER events_no_update BEFORE UPDATE ON events BEGIN
    SELECT RAISE(ABORT, 'operational events are append-only');
END;
CREATE TRIGGER events_no_delete BEFORE DELETE ON events BEGIN
    SELECT RAISE(ABORT, 'operational events are append-only');
END;
"""
_INSERT_GUARD = """
CREATE TRIGGER events_no_replace BEFORE INSERT ON events
WHEN NEW.idempotency_key IS NULL OR EXISTS (
    SELECT 1 FROM events
    WHERE seq = NEW.seq OR event_id = NEW.event_id
       OR (NEW.idempotency_key IS NOT NULL AND idempotency_key = NEW.idempotency_key)
)
BEGIN
    SELECT RAISE(ABORT, 'operational events are append-only and require an idempotency key');
END;
"""
_UPDATE_GUARD = """
CREATE TRIGGER events_no_update BEFORE UPDATE ON events BEGIN
    SELECT RAISE(ABORT, 'operational events are append-only');
END
"""
_DELETE_GUARD = """
CREATE TRIGGER events_no_delete BEFORE DELETE ON events BEGIN
    SELECT RAISE(ABORT, 'operational events are append-only');
END
"""


def _validate_guards(db: sqlite3.Connection, *, replacement: bool) -> None:
    expected = {"events_no_update": _UPDATE_GUARD, "events_no_delete": _DELETE_GUARD}
    if replacement:
        expected["events_no_replace"] = _INSERT_GUARD
    actual = {
        row[0]: row[1] for row in db.execute(
            "SELECT name,sql FROM sqlite_master WHERE type='trigger' AND tbl_name='events'"
        )
    }
    for name, sql in expected.items():
        if actual.get(name) != sql.strip().removesuffix(";"):
            raise ValueError(f"operational event guard {name} is missing or incompatible")


def _install_guard(db: sqlite3.Connection) -> None:
    db.execute(_INSERT_GUARD)


def _verify_backup(db: sqlite3.Connection, backup: sqlite3.Connection) -> None:
    if backup.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise ValueError("backup failed SQLite integrity check")
    queries = ["SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name"]
    tables = db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
    for row in tables:
        name = row[0].replace('"', '""')
        queries.append(f'SELECT * FROM "{name}"')
    missing = object()
    for query in queries:
        for current, saved in zip_longest(db.execute(query), backup.execute(query), fillvalue=missing):
            if (
                current is missing or saved is missing or len(current) != len(saved)
                or any(type(a) is not type(b) or a != b for a, b in zip(current, saved))
            ):
                raise ValueError("backup does not match the operational database")


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _utc(value: str) -> str:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.utcoffset() is None:
        raise ValueError("observation time must have a UTC offset")
    return parsed.astimezone(timezone.utc).isoformat()


def _token(value: str) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def _registry_matches(path: str | Path | None, observation: ByteObservation) -> list[str] | None:
    if path is None:
        return None
    uri = Path(path).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        rows = db.execute(
            "SELECT asset_id, size_bytes FROM assets WHERE sha256 = ? ORDER BY asset_id",
            (observation.sha256,),
        ).fetchall()
    if any(row[1] != observation.byte_length for row in rows):
        raise ValueError("registry contains conflicting byte lengths for the observed digest")
    return [row[0] for row in rows]


class EventStore:
    """Separate operational database; it is not the custody journal."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        with closing(self._connect()) as db:
            row = db.execute("SELECT value FROM metadata WHERE key='schema'").fetchone()
            if row is None or row[0] != SCHEMA_VERSION:
                raise ValueError("unsupported operational database schema")
            revision = db.execute("SELECT value FROM metadata WHERE key='integrity_revision'").fetchone()
            if revision is None:
                raise ValueError("legacy event database requires a verified backup and migrate_v1")
            if revision[0] != _INTEGRITY_REVISION:
                raise ValueError("unsupported operational integrity revision")
            _validate_guards(db, replacement=True)

    @classmethod
    def migrate_v1(cls, path: str | Path, *, backup_path: str | Path) -> EventStore:
        """Upgrade a legacy store only after verifying a separate SQLite backup."""
        db_path, saved_path = Path(path), Path(backup_path)
        if os.path.samefile(db_path, saved_path):
            raise ValueError("backup must be a separate file")
        store = cls.__new__(cls)
        store.path = db_path
        with closing(store._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT value FROM metadata WHERE key='schema'").fetchone()
            if row is None or row[0] != SCHEMA_VERSION:
                raise ValueError("unsupported operational database schema")
            revision = db.execute("SELECT value FROM metadata WHERE key='integrity_revision'").fetchone()
            if revision is not None:
                if revision[0] != _INTEGRITY_REVISION:
                    raise ValueError("unsupported operational integrity revision")
            else:
                _validate_guards(db, replacement=False)
                uri = saved_path.resolve().as_uri() + "?mode=ro"
                with closing(sqlite3.connect(uri, uri=True)) as backup:
                    backup.execute("BEGIN")
                    _verify_backup(db, backup)
                _install_guard(db)
                db.execute(
                    "INSERT INTO metadata(key,value) VALUES ('integrity_revision', ?)",
                    (_INTEGRITY_REVISION,),
                )
        return cls(db_path)

    @classmethod
    def create(cls, path: str | Path, node_id: str) -> EventStore:
        if not isinstance(node_id, str) or not node_id:
            raise ValueError("node_id is required")
        db_path = Path(path)
        fd = os.open(db_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        with closing(sqlite3.connect(db_path)) as db, db:
            db.execute("PRAGMA recursive_triggers=ON")
            db.executescript("BEGIN IMMEDIATE;\n" + _SCHEMA + _INSERT_GUARD)
            db.executemany("INSERT INTO metadata(key,value) VALUES (?,?)", [
                ("schema", SCHEMA_VERSION), ("node_id", node_id),
                ("integrity_revision", _INTEGRITY_REVISION),
            ])
        return cls(db_path)

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path.resolve().as_uri() + "?mode=rw", uri=True, timeout=20)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA synchronous=FULL")
        db.execute("PRAGMA recursive_triggers=ON")
        return db

    @staticmethod
    def _node_id(db: sqlite3.Connection) -> str:
        return db.execute("SELECT value FROM metadata WHERE key='node_id'").fetchone()[0]

    @staticmethod
    def _insert(
        db: sqlite3.Connection, event_type: str, arrival_id: str,
        request_json: str, snapshot: dict[str, Any], idempotency_key: str | None,
        detail: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        previous = db.execute("SELECT event_id FROM events ORDER BY seq DESC LIMIT 1").fetchone()
        event_id = arrival_id if event_type == "arrival" else str(uuid4())
        event = {
            "schema": SCHEMA_VERSION, "event_id": event_id, "arrival_event_id": arrival_id,
            "node_id": EventStore._node_id(db), "type": event_type,
            "recorded_at": datetime.now(timezone.utc).isoformat(),
            "previous_event_id": previous["event_id"] if previous else None,
            "ticker": snapshot,
        }
        if detail is not None:
            event["detail"] = dict(detail)
        if idempotency_key is not None:
            event["idempotency_key"] = idempotency_key
        cursor = db.execute(
            "INSERT INTO events(event_id,arrival_id,event_type,idempotency_key,request_json,event_json) VALUES (?,?,?,?,?,?)",
            (event_id, arrival_id, event_type, idempotency_key, request_json, _json(event)),
        )
        event["sequence"] = cursor.lastrowid
        return event

    def record_arrival(
        self, *, idempotency_key: str, source: SourceDescription,
        observed_at: str, observation: ByteObservation | None,
        registry_path: str | Path | None = None,
        reconciliation: Mapping[str, Any] | None = None,
        evidence_refs: list[str] | None = None,
    ) -> dict[str, Any]:
        if not _token(idempotency_key):
            raise ValueError("idempotency_key must be a protected 64-character token")
        if not isinstance(source, SourceDescription) or (observation is not None and not isinstance(observation, ByteObservation)):
            raise TypeError("invalid source or observation")
        evidence_refs = [] if evidence_refs is None else list(evidence_refs)
        if any(not _token(ref) for ref in evidence_refs):
            raise ValueError("evidence references must be protected tokens")
        source_data = json.loads(_json(asdict(source)))
        reconciliation_status = {"asset_to_certificate": "NOT_RUN", "certificate_to_manifest": "NOT_RUN"}
        if reconciliation is not None:
            checks = reconciliation.get("checks")
            if not isinstance(checks, Mapping):
                raise ValueError("reconciliation must include per-link checks")
            for name in reconciliation_status:
                check = checks.get(name)
                if not isinstance(check, Mapping) or check.get("status") not in _RECONCILIATION:
                    raise ValueError("invalid reconciliation outcome")
                reconciliation_status[name] = check["status"]
        if "MATCH" in reconciliation_status.values() and not evidence_refs:
            raise ValueError("matching reconciliation requires evidence references")
        request = {
            "source": source_data, "observed_at": _utc(observed_at),
            "observation": asdict(observation) if observation else None,
            "reconciliation": reconciliation_status,
            "evidence_refs": evidence_refs,
        }
        request_json = _json(request)

        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("SELECT seq,request_json,event_json FROM events WHERE idempotency_key=?", (idempotency_key,)).fetchone()
            if existing is not None:
                if existing["request_json"] != request_json:
                    raise ValueError("idempotency key reused for a different arrival")
                event = json.loads(existing["event_json"])
                event["sequence"] = existing["seq"]
                return event

            matches = _registry_matches(registry_path, observation) if observation else None
            byte_status = "UNKNOWN" if matches is None else ("KNOWN" if matches else "NEW")
            relationship = "UNRESOLVED"
            relationship_refs = []
            first_seen = request["observed_at"]
            if observation:
                rows = db.execute("SELECT event_json FROM events WHERE event_type='arrival' ORDER BY seq").fetchall()
                for row in rows:
                    prior = json.loads(row["event_json"])["ticker"]
                    if prior["sha256"] == observation.sha256:
                        if prior["byte_length"] != observation.byte_length:
                            raise ValueError("prior observation has a conflicting byte length for the digest")
                        byte_status = "KNOWN"
                        if datetime.fromisoformat(prior["first_observed_at"]) < datetime.fromisoformat(first_seen):
                            first_seen = prior["first_observed_at"]
                    if (
                        source.reference_is_stable
                        and prior["source"]["reference_is_stable"]
                        and prior["source"]["source_type"] == source.source_type
                        and prior["source"]["reference_token"] == source.reference_token
                        and prior["sha256"] is not None
                        and prior["sha256"] != observation.sha256
                    ):
                        relationship = "CHANGED"
                        relationship_refs.append(json.loads(row["event_json"])["arrival_event_id"])
            arrival_id = str(uuid4())
            time_values: dict[str, set[str]] = {}
            for timestamp in source.timestamps:
                time_values.setdefault(timestamp.kind, set()).add(_utc(timestamp.value))
            discrepancies = [
                f"conflicting_{kind}_timestamps"
                for kind, values in sorted(time_values.items()) if len(values) > 1
            ]
            if any(status in {"MISMATCH", "INVALID_FORMAT"} for status in reconciliation_status.values()):
                discrepancies.append("reconciliation_discrepancy")
            snapshot = {
                "asset_id": matches[0] if matches is not None and len(matches) == 1 else None,
                "matching_asset_ids": matches or [], "source": source_data,
                "observed_at": request["observed_at"], "first_observed_at": first_seen,
                "sha256": observation.sha256 if observation else None,
                "byte_length": observation.byte_length if observation else None,
                "hash_verification": "REPORTED" if observation else "UNVERIFIED",
                "reconciliation": reconciliation_status,
                "dimensions": {
                    "byte_observation": byte_status, "relationship": relationship,
                    "review": "UNREVIEWED", "custody": "PENDING",
                    "signature": "UNVERIFIED", "rights": "UNVERIFIED",
                },
                "relationship_refs": relationship_refs, "evidence_refs": evidence_refs, "discrepancies": discrepancies,
                "processing_state": "OBSERVED",
            }
            return self._insert(db, "arrival", arrival_id, request_json, snapshot, idempotency_key)

    def append_event(
        self, arrival_id: str, event_type: str, *, changes: Mapping[str, str],
        evidence_refs: list[str], note: str, occurred_at: str, idempotency_key: str,
        processing_state: str | None = None, hash_verification: str | None = None,
        reconciliation: Mapping[str, str] | None = None,
        relationship_refs: list[str] | None = None,
    ) -> dict[str, Any]:
        if not _token(idempotency_key):
            raise ValueError("idempotency_key must be a protected 64-character token")
        if event_type not in _EVENT_TYPES:
            raise ValueError("unsupported operational event type")
        if not isinstance(note, str) or not note:
            raise ValueError("explanation is required")
        changes = dict(changes)
        evidence_refs = list(evidence_refs)
        reconciliation = dict(reconciliation) if reconciliation is not None else None
        relationship_refs = list(relationship_refs) if relationship_refs is not None else None
        if any(not _token(ref) for ref in evidence_refs):
            raise ValueError("evidence references must be protected tokens")
        for field, value in changes.items():
            if field not in _DIMENSIONS or value not in _DIMENSIONS[field]:
                raise ValueError(f"unsupported {field} status")
        if processing_state is not None and processing_state not in _PROCESSING:
            raise ValueError("unsupported processing state")
        if hash_verification is not None and hash_verification not in _HASH_STATUS:
            raise ValueError("unsupported hash verification state")
        if reconciliation is not None and (
            set(reconciliation) - {"asset_to_certificate", "certificate_to_manifest"}
            or any(value not in _RECONCILIATION for value in reconciliation.values())
        ):
            raise ValueError("invalid reconciliation outcome")
        if (
            changes.get("signature") == "VALID" or hash_verification == "VERIFIED"
            or (reconciliation is not None and "MATCH" in reconciliation.values())
        ) and not evidence_refs:
            raise ValueError("positive verification assertions require evidence references")
        if relationship_refs is not None and any(not isinstance(ref, str) or not ref for ref in relationship_refs):
            raise ValueError("invalid relationship reference")
        request = {
            "arrival_id": arrival_id, "event_type": event_type,
            "changes": dict(changes), "evidence_refs": list(evidence_refs),
            "note": note, "occurred_at": _utc(occurred_at),
            "processing_state": processing_state, "hash_verification": hash_verification,
            "reconciliation": dict(reconciliation) if reconciliation is not None else None,
            "relationship_refs": list(relationship_refs) if relationship_refs is not None else None,
        }
        request_json = _json(request)
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                "SELECT seq,event_type,arrival_id,request_json,event_json FROM events WHERE idempotency_key=?",
                (idempotency_key,),
            ).fetchone()
            if existing is not None:
                if (
                    existing["event_type"] != event_type or existing["arrival_id"] != arrival_id
                    or existing["request_json"] != request_json
                ):
                    raise ValueError("idempotency key reused for a different operation")
                event = json.loads(existing["event_json"])
                event["sequence"] = existing["seq"]
                return event
            row = db.execute("SELECT event_json FROM events WHERE arrival_id=? ORDER BY seq DESC LIMIT 1", (arrival_id,)).fetchone()
            if row is None:
                raise ValueError("unknown arrival")
            snapshot = json.loads(row["event_json"])["ticker"]
            snapshot["dimensions"].update(changes)
            snapshot["evidence_refs"] = list(dict.fromkeys(snapshot["evidence_refs"] + list(evidence_refs)))
            if processing_state is not None:
                snapshot["processing_state"] = processing_state
            if hash_verification is not None:
                if hash_verification == "VERIFIED" and snapshot["sha256"] is None:
                    raise ValueError("cannot verify a missing digest")
                snapshot["hash_verification"] = hash_verification
            if reconciliation is not None:
                snapshot["reconciliation"].update(reconciliation)
                snapshot["discrepancies"] = [
                    item for item in snapshot["discrepancies"] if item != "reconciliation_discrepancy"
                ]
                if any(value in {"MISMATCH", "INVALID_FORMAT"} for value in snapshot["reconciliation"].values()):
                    snapshot["discrepancies"].append("reconciliation_discrepancy")
            if relationship_refs is not None:
                snapshot["relationship_refs"] = list(relationship_refs)
            detail = {key: value for key, value in request.items() if key not in {"arrival_id", "event_type"}}
            return self._insert(db, event_type, arrival_id, request_json, snapshot, idempotency_key, detail)

    def page(self, *, after: int = 0, limit: int = 100) -> list[dict[str, Any]]:
        if type(after) is not int or after < 0 or type(limit) is not int or not 1 <= limit <= 500:
            raise ValueError("invalid cursor or page limit")
        with closing(self._connect()) as db:
            rows = db.execute("SELECT seq,event_json FROM events WHERE seq>? ORDER BY seq LIMIT ?", (after, limit)).fetchall()
        result = []
        for row in rows:
            event = json.loads(row["event_json"])
            event["sequence"] = row["seq"]
            result.append(event)
        return result

    def consume_once(self, consumer: str, sequence: int, handler: Callable[[sqlite3.Connection, dict[str, Any]], None]) -> bool:
        """Run handler and receipt in one transaction on this database only."""
        if not isinstance(consumer, str) or not consumer or type(sequence) is not int or sequence < 1:
            raise ValueError("consumer and positive sequence are required")
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT event_id,event_json FROM events WHERE seq=?", (sequence,)).fetchone()
            if row is None:
                raise ValueError("event not found")
            inserted = db.execute(
                "INSERT OR IGNORE INTO consumer_receipts(consumer,event_id) VALUES (?,?)",
                (consumer, row["event_id"]),
            ).rowcount
            if not inserted:
                return False
            event = json.loads(row["event_json"])
            event["sequence"] = sequence
            handler(db, event)
            return True
