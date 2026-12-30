#!/usr/bin/env python3
"""Local SHA-256 fingerprint utility. Standard library only; no network access."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


def fingerprint_file(path: str | Path) -> dict[str, str | int]:
    selected = Path(path).expanduser()
    if not selected.is_file():
        raise ValueError("Selected path is not a regular file")
    digest = hashlib.sha256()
    size = 0
    with selected.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            size += len(chunk)
            digest.update(chunk)
    return {
        "filename": selected.name,
        "size_bytes": size,
        "algorithm": "SHA-256",
        "sha256": digest.hexdigest(),
    }


def verify_digest(actual: str, expected: str) -> str:
    normalized = expected.strip().lower()
    if not re.fullmatch(r"[0-9a-f]{64}", normalized):
        raise ValueError("Expected SHA-256 must be exactly 64 hexadecimal characters")
    return "MATCH" if actual == normalized else "MISMATCH"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Calculate a SHA-256 fingerprint for a local file."
    )
    parser.add_argument("file", help="Path to the file selected by the user")
    parser.add_argument("--verify", help="Expected 64-character SHA-256 digest")
    args = parser.parse_args()

    try:
        result = fingerprint_file(args.file)
        result["status"] = "SUCCESS"
        result["verification"] = (
            verify_digest(str(result["sha256"]), args.verify)
            if args.verify is not None
            else "NOT REQUESTED"
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
