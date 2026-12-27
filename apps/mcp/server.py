"""MCP adapter for HAKUMADI, using stdio transport."""
from __future__ import annotations

import os
from pathlib import Path

from core.application.service import HAKUMADIService


def build_server(home: str | Path | None = None):
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:
        raise RuntimeError(
            "MCP support is optional. Install it with: pip install 'hakumadi[mcp]'"
        ) from exc

    resolved_home = Path(home or os.environ.get("HAKUMADI_HOME", "./var")).expanduser().resolve()
    configured = os.environ.get("HAKUMADI_ALLOWED_ROOTS", "")
    roots = [Path(item).expanduser().resolve() for item in configured.split(os.pathsep) if item]
    if not roots:
        roots = [resolved_home]

    service = HAKUMADIService(resolved_home, allowed_roots=roots)
    server = FastMCP("HAKUMADI")

    @server.tool()
    def hakumadi_status() -> dict:
        """Return local registry/runtime presence without exposing secrets."""
        result = service.status()
        result["interfaces"] = ["cli", "mcp", "python"]
        return result

    @server.tool()
    def hakumadi_inspect(path: str) -> dict:
        """Read file metadata. The path must be inside an allowed root."""
        return service.inspect(path)

    @server.tool()
    def hakumadi_fingerprint(path: str) -> dict:
        """Calculate SHA-256 and byte length without modifying the file."""
        return service.fingerprint(path)

    @server.tool()
    def hakumadi_ingest(path: str) -> dict:
        """Preserve and register a file, then create its signed receipt."""
        return service.ingest(path)

    @server.tool()
    def hakumadi_verify_receipt(receipt_path: str) -> dict:
        """Verify a receipt signature; does not prove signer identity or ownership."""
        return service.verify_receipt(receipt_path)

    @server.tool()
    def hakumadi_verify_asset(path: str, receipt_path: str) -> dict:
        """Verify signature and compare supplied file bytes to the receipt digest."""
        return service.verify_asset(path, receipt_path)

    return server


def run(home: str | Path | None = None) -> None:
    build_server(home).run(transport="stdio")


def main() -> None:
    run()


if __name__ == "__main__":
    main()
