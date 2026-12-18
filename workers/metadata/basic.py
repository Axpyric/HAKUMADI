from __future__ import annotations
import mimetypes
from pathlib import Path


def inspect_file(path: str | Path) -> dict:
    file_path = Path(path)
    media_type, _ = mimetypes.guess_type(file_path.name)
    return {"filename": file_path.name, "size_bytes": file_path.stat().st_size, "media_type": media_type or "application/octet-stream", "metadata_extraction": "filename-and-filesystem-only"}
