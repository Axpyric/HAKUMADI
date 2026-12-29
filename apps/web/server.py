"""Local-only browser interface for HAKUMADI.

Binds to loopback only. Uploaded files are written to a private runtime inbox,
then passed to the shared HAKUMADI application service.
"""
from __future__ import annotations

import argparse
import json
import re
import uuid
from email import policy
from email.parser import BytesParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from core.application.service import HAKUMADIService

MAX_UPLOAD_BYTES = 25 * 1024 * 1024
_RECEIPT_ID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")


def _json_bytes(value: dict) -> bytes:
    return json.dumps(value, indent=2).encode("utf-8")


def _multipart_fields(content_type: str, body: bytes) -> dict[str, tuple[str, bytes]]:
    message = BytesParser(policy=policy.default).parsebytes(
        b"Content-Type: " + content_type.encode("ascii", "strict")
        + b"\r\nMIME-Version: 1.0\r\n\r\n" + body
    )
    if not message.is_multipart():
        raise ValueError("Expected multipart/form-data upload")
    fields: dict[str, tuple[str, bytes]] = {}
    for part in message.iter_parts():
        if part.get_content_disposition() != "form-data":
            continue
        name = part.get_param("name", header="content-disposition")
        filename = part.get_filename()
        if not name:
            continue
        payload = part.get_payload(decode=True) or b""
        fields[str(name)] = (str(filename or ""), payload)
    return fields


class HAKUMADIRequestHandler(BaseHTTPRequestHandler):
    server_version = "HAKUMADI-Local/0.1"
    sys_version = ""

    @property
    def runtime_home(self) -> Path:
        return self.server.runtime_home  # type: ignore[attr-defined]

    def log_message(self, format: str, *args) -> None:
        return

    def _send(self, status: int, payload: bytes, content_type: str = "application/json; charset=utf-8",
              extra_headers: dict[str, str] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:")
        for key, value in (extra_headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(payload)

    def _json(self, status: int, value: dict) -> None:
        self._send(status, _json_bytes(value))

    def _local_request_allowed(self) -> bool:
        host = (self.headers.get("Host") or "").lower()
        if not (host.startswith("127.0.0.1:") or host.startswith("localhost:")):
            return False
        origin = self.headers.get("Origin")
        if origin:
            parsed = urlparse(origin)
            if parsed.scheme != "http" or parsed.netloc.lower() != host:
                return False
            if parsed.hostname not in {"127.0.0.1", "localhost"}:
                return False
        return True

    def _read_upload(self) -> dict[str, tuple[str, bytes]]:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise ValueError("Invalid Content-Length") from exc
        if length <= 0:
            raise ValueError("No upload body received")
        if length > MAX_UPLOAD_BYTES:
            raise OverflowError(f"Upload exceeds the {MAX_UPLOAD_BYTES // (1024 * 1024)} MB limit")
        content_type = self.headers.get("Content-Type", "")
        if not content_type.lower().startswith("multipart/form-data;"):
            raise ValueError("Expected multipart/form-data")
        return _multipart_fields(content_type, self.rfile.read(length))

    def do_GET(self) -> None:
        if not self._local_request_allowed():
            self._json(403, {"error": "Requests must originate from the local interface"})
            return
        route = urlparse(self.path).path
        if route == "/":
            page = Path(__file__).with_name("index.html").read_bytes()
            self._send(200, page, "text/html; charset=utf-8")
            return
        if route == "/api/status":
            self._json(200, HAKUMADIService(self.runtime_home).status())
            return
        match = re.fullmatch(r"/api/receipt/([^/]+)\.json", route)
        if match:
            receipt_id = unquote(match.group(1))
            if not _RECEIPT_ID.fullmatch(receipt_id):
                self._json(400, {"error": "Invalid receipt identifier"})
                return
            path = self.runtime_home / "receipts" / f"{receipt_id}.json"
            if not path.is_file():
                self._json(404, {"error": "Receipt not found"})
                return
            self._send(200, path.read_bytes(), "application/json",
                       {"Content-Disposition": f'attachment; filename="{receipt_id}.json"'})
            return
        self._json(404, {"error": "Not found"})

    def do_POST(self) -> None:
        if not self._local_request_allowed():
            self._json(403, {"error": "Requests must originate from the local interface"})
            return
        route = urlparse(self.path).path
        if route not in {"/api/ingest", "/api/verify"}:
            self._json(404, {"error": "Not found"})
            return
        try:
            fields = self._read_upload()
            inbox = self.runtime_home / "inbox"
            inbox.mkdir(parents=True, exist_ok=True)
            service = HAKUMADIService(self.runtime_home, allowed_roots=[inbox, self.runtime_home / "receipts"])
            if route == "/api/ingest":
                filename, data = fields.get("asset", ("", b""))
                if not filename or not data:
                    raise ValueError("Choose a non-empty asset file")
                temp_dir = inbox / str(uuid.uuid4())
                temp_dir.mkdir()
                temp_path = temp_dir / Path(filename).name
                try:
                    temp_path.write_bytes(data)
                    result = service.ingest(temp_path)
                finally:
                    temp_path.unlink(missing_ok=True)
                    temp_dir.rmdir()
                asset = result["asset"]
                receipt_id = Path(result["receipt_path"]).stem
                self._json(200, {
                    "status": result["status"],
                    "asset": {
                        "asset_id": asset["asset_id"],
                        "filename": asset["filename"],
                        "bytes": asset["size_bytes"],
                        "media_type": asset["media_type"],
                        "sha256": asset["sha256"],
                    },
                    "receipt_id": receipt_id,
                    "receipt_url": f"/api/receipt/{receipt_id}.json",
                    "verification_scope": result["verification_scope"],
                })
                return

            asset_name, asset_data = fields.get("asset", ("", b""))
            receipt_name, receipt_data = fields.get("receipt", ("", b""))
            if not asset_name or not receipt_data:
                raise ValueError("Choose both the original asset and its receipt")
            temp_dir = inbox / str(uuid.uuid4())
            temp_dir.mkdir()
            asset_path = temp_dir / Path(asset_name).name
            receipt_path = temp_dir / "receipt.json"
            try:
                asset_path.write_bytes(asset_data)
                receipt_path.write_bytes(receipt_data)
                result = service.verify_asset(asset_path, receipt_path)
            finally:
                asset_path.unlink(missing_ok=True)
                receipt_path.unlink(missing_ok=True)
                temp_dir.rmdir()
            self._json(200, result)
        except OverflowError as exc:
            self._json(413, {"error": str(exc)})
        except (ValueError, OSError) as exc:
            self._json(400, {"error": str(exc)})
        except Exception:
            self._json(500, {"error": "The operation failed. Check the local application logs and runtime state."})


class HAKUMADIServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address: tuple[str, int], runtime_home: str | Path):
        self.runtime_home = Path(runtime_home).expanduser().resolve()
        super().__init__(address, HAKUMADIRequestHandler)


def serve(home: str | Path = "./var", host: str = "127.0.0.1", port: int = 8765) -> None:
    if host not in {"127.0.0.1", "localhost"}:
        raise ValueError("The browser command center may bind to IPv4 loopback only (127.0.0.1)")
    server = HAKUMADIServer((host, port), home)
    print(f"HAKUMADI Command Center: http://127.0.0.1:{server.server_address[1]}")
    print(f"Runtime directory: {server.runtime_home}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping HAKUMADI Command Center.")
    finally:
        server.server_close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Start the local HAKUMADI browser command center")
    parser.add_argument("--home", default="./var")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    serve(args.home, args.host, args.port)


if __name__ == "__main__":
    main()
