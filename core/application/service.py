"""Stable application facade shared by CLI and MCP adapters.

This layer delegates cryptographic and registry operations to the existing
HAKUMADI core. Read-only operations do not initialize or mutate the registry.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

from core.fingerprint.sha256 import sha256_file
from core.provenance.workflow import ProvenanceWorkflow
from core.receipt.service import verify_asset_against_receipt, verify_receipt
from workers.metadata.basic import inspect_file


class HAKUMADIService:
    def __init__(self, home: str | Path, allowed_roots: Iterable[str | Path] | None = None):
        self.home = Path(home).expanduser().resolve()
        self._workflow: ProvenanceWorkflow | None = None
        self.allowed_roots = tuple(
            Path(root).expanduser().resolve() for root in (allowed_roots or ())
        )

    @property
    def workflow(self) -> ProvenanceWorkflow:
        if self._workflow is None:
            self._workflow = ProvenanceWorkflow(self.home)
        return self._workflow

    def _file(self, value: str | Path) -> Path:
        path = Path(value).expanduser().resolve(strict=True)
        if not path.is_file():
            raise ValueError("source must be a regular file")
        if self.allowed_roots and not any(path == root or root in path.parents for root in self.allowed_roots):
            raise PermissionError("path is outside configured HAKUMADI allowed roots")
        return path

    def inspect(self, source: str | Path) -> dict:
        return inspect_file(self._file(source))

    def fingerprint(self, source: str | Path) -> dict:
        path = self._file(source)
        return {"path": str(path), "sha256": sha256_file(path), "bytes": path.stat().st_size}

    def ingest(self, source: str | Path) -> dict:
        result = self.workflow.ingest(self._file(source))
        return {
            "status": "SUCCESS",
            "asset": result["asset"],
            "receipt_path": result["receipt_path"],
            "verification_scope": (
                "The receipt signs an attestation and identifies the observed bytes; "
                "it does not establish legal authorship, ownership, or custody."
            ),
        }

    def verify_receipt(self, receipt: str | Path) -> dict:
        return verify_receipt(self._file(receipt))

    def verify_asset(self, source: str | Path, receipt: str | Path) -> dict:
        return verify_asset_against_receipt(self._file(source), self._file(receipt))

    def status(self) -> dict:
        return {
            "home": str(self.home),
            "registry_present": (self.home / "registry.sqlite3").is_file(),
            "signing_key_present": (self.home / "keys" / "signing_ed25519.pem").is_file(),
            "originals_directory_present": (self.home / "originals").is_dir(),
            "receipts_directory_present": (self.home / "receipts").is_dir(),
            "interfaces": ["cli", "python"],
            "mcp": "optional adapter; install hakumadi[mcp]",
        }
