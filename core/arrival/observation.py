from __future__ import annotations

import hashlib
import hmac
import os
import stat
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Protocol

SOURCE_TYPES = frozenset({
    "local_file", "local_folder", "external_drive", "phone_upload", "email",
    "message", "cloud_export", "zip_archive", "upload", "other",
})


@dataclass(frozen=True)
class TimeObservation:
    kind: str
    value: str
    provenance: str

    def __post_init__(self) -> None:
        if self.kind not in {"created", "modified", "embedded"}:
            raise ValueError("unsupported source time kind")
        if not self.provenance:
            raise ValueError("timestamp provenance is required")
        parsed = datetime.fromisoformat(self.value.replace("Z", "+00:00"))
        if parsed.utcoffset() is None:
            raise ValueError("source timestamps must include an offset")


@dataclass(frozen=True)
class SourceDescription:
    source_type: str
    reference_token: str | None = None
    reference_is_stable: bool = False
    version_token: str | None = None
    timestamps: tuple[TimeObservation, ...] = ()
    access_limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.source_type not in SOURCE_TYPES:
            raise ValueError("unsupported source type")
        if type(self.reference_is_stable) is not bool or (self.reference_is_stable and self.reference_token is None):
            raise ValueError("stable references require a protected source reference")
        for token in (self.reference_token, self.version_token):
            if token is not None and (
                len(token) != 64 or any(c not in "0123456789abcdef" for c in token)
            ):
                raise ValueError("source references must be protected tokens")
        if any(not isinstance(item, TimeObservation) for item in self.timestamps):
            raise TypeError("timestamps must be TimeObservation values")
        if any(not isinstance(item, str) or not item for item in self.access_limitations):
            raise ValueError("access limitations must be non-empty strings")


def protect_reference(secret: bytes, source_type: str, reference: str) -> str:
    """Derive a stable private reference token; retain the secret separately."""
    if not isinstance(secret, bytes) or len(secret) < 32:
        raise ValueError("reference secret must be at least 32 bytes")
    if source_type not in SOURCE_TYPES or not isinstance(reference, str) or not reference:
        raise ValueError("source type and reference are required")
    message = b"hakumadi-source-reference/1\0" + source_type.encode() + b"\0" + reference.encode()
    return hmac.new(secret, message, hashlib.sha256).hexdigest()


@dataclass(frozen=True)
class ByteObservation:
    sha256: str
    byte_length: int

    def __post_init__(self) -> None:
        if len(self.sha256) != 64 or any(c not in "0123456789abcdef" for c in self.sha256):
            raise ValueError("sha256 must be a lowercase digest")
        if type(self.byte_length) is not int or self.byte_length < 0:
            raise ValueError("byte_length must be a non-negative integer")


class SourceAdapter(Protocol):
    def describe(self) -> SourceDescription:
        """Return available source observations without claiming custody."""

    def observe(self) -> ByteObservation:
        """Observe bytes without modifying the source."""


@dataclass(frozen=True)
class LocalFileAdapter:
    path: Path
    source: SourceDescription

    def describe(self) -> SourceDescription:
        return self.source

    def observe(self) -> ByteObservation:
        with self.path.open("rb") as stream:
            before = os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode):
                raise ValueError("source must be a regular file")
            digest = hashlib.sha256()
            length = 0
            while chunk := stream.read(1024 * 1024):
                digest.update(chunk)
                length += len(chunk)
            after = os.fstat(stream.fileno())
            if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
                after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns
            ) or length != after.st_size:
                raise RuntimeError("source changed during observation")
        return ByteObservation(digest.hexdigest(), length)
