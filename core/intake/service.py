from __future__ import annotations
import shutil
from pathlib import Path
from core.fingerprint.sha256 import sha256_file


def preserve_original(source: str | Path, originals_dir: str | Path) -> tuple[Path, str]:
    """Copy a source file into content-addressed storage without modifying it."""
    src = Path(source).expanduser().resolve(strict=True)
    if not src.is_file():
        raise ValueError("Intake source must be a regular file")
    digest = sha256_file(src)
    target_dir = Path(originals_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    # Keep the original extension for usability; the digest remains the identity.
    safe_name = Path(src.name).name.replace("/", "_").replace("\\", "_")
    target = target_dir / f"{digest}_{safe_name}"
    if target.exists():
        if sha256_file(target) != digest:
            raise RuntimeError("Content-addressed path exists but its bytes do not match")
        return target, digest
    with src.open("rb") as read_stream, target.open("xb") as write_stream:
        shutil.copyfileobj(read_stream, write_stream)
    if sha256_file(target) != digest:
        target.unlink(missing_ok=True)
        raise IOError("Copied original failed post-copy hash verification")
    return target, digest
