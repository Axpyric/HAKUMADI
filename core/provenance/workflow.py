from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from core.intake.service import preserve_original
from core.registry.sqlite_registry import SQLiteRegistry
from core.receipt.service import create_receipt
from workers.metadata.basic import inspect_file

class ProvenanceWorkflow:
    def __init__(self, home: str | Path):
        self.home = Path(home)
        self.originals = self.home / "originals"
        self.database = self.home / "registry.sqlite3"
        self.keys = self.home / "keys" / "signing_ed25519.pem"
        self.receipts = self.home / "receipts"
        self.registry = SQLiteRegistry(self.database)

    def ingest(self, source: str | Path) -> dict:
        source_path = Path(source).expanduser().resolve(strict=True)
        metadata = inspect_file(source_path)
        preserved_path, digest = preserve_original(source_path, self.originals)
        asset = {
            "asset_id": str(uuid4()),
            "sha256": digest,
            "original_path": str(preserved_path.resolve()),
            "filename": metadata["filename"],
            "size_bytes": metadata["size_bytes"],
            "media_type": metadata["media_type"],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "metadata": {"metadata_extraction": metadata["metadata_extraction"]},
        }
        self.registry.register(asset)
        receipt_path = self.receipts / f"{asset['asset_id']}.json"
        receipt = create_receipt(asset, self.keys, receipt_path)
        return {"asset": asset, "receipt_path": str(receipt_path.resolve()), "receipt": receipt}
