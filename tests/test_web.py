from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request

from apps.web.server import HAKUMADIServer


def _multipart(fields: dict[str, tuple[str, bytes]]) -> tuple[str, bytes]:
    boundary = "hakumadi-test-boundary"
    chunks = []
    for name, (filename, data) in fields.items():
        chunks.append(f"--{boundary}\r\n".encode())
        chunks.append(
            f'Content-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'.encode()
        )
        chunks.append(b"Content-Type: application/octet-stream\r\n\r\n")
        chunks.append(data)
        chunks.append(b"\r\n")
    chunks.append(f"--{boundary}--\r\n".encode())
    return f"multipart/form-data; boundary={boundary}", b"".join(chunks)


def _request(server, path: str, fields: dict[str, tuple[str, bytes]] | None = None):
    url = f"http://127.0.0.1:{server.server_address[1]}{path}"
    headers = {"Host": f"127.0.0.1:{server.server_address[1]}"}
    data = None
    if fields is not None:
        content_type, data = _multipart(fields)
        headers["Content-Type"] = content_type
    request = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(request) as response:
        return response.status, response.headers, response.read()


def test_browser_intake_receipt_download_and_verify(tmp_path):
    server = HAKUMADIServer(("127.0.0.1", 0), tmp_path / "runtime")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        original = b"HAKUMADI product acceptance test asset"
        status, _, body = _request(
            server, "/api/ingest", {"asset": ("sample.bin", original)}
        )
        assert status == 200
        result = json.loads(body)
        assert result["status"] == "SUCCESS"
        assert len(result["asset"]["sha256"]) == 64
        assert result["asset"]["filename"] == "sample.bin"

        status, _, receipt_bytes = _request(server, result["receipt_url"])
        assert status == 200
        receipt = json.loads(receipt_bytes)
        assert receipt["signature"]["algorithm"] == "Ed25519"

        status, _, verified = _request(
            server,
            "/api/verify",
            {
                "asset": ("sample.bin", original),
                "receipt": ("receipt.json", receipt_bytes),
            },
        )
        assert status == 200
        assert json.loads(verified)["valid"] is True

        status, _, changed = _request(
            server,
            "/api/verify",
            {
                "asset": ("sample.bin", b"tampered asset bytes"),
                "receipt": ("receipt.json", receipt_bytes),
            },
        )
        assert status == 200
        assert json.loads(changed)["valid"] is False
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_server_refuses_non_loopback_binding(tmp_path):
    import pytest
    from apps.web.server import serve

    with pytest.raises(ValueError):
        serve(tmp_path, host="0.0.0.0", port=0)


def test_homepage_served_from_local_server(tmp_path):
    server = HAKUMADIServer(("127.0.0.1", 0), tmp_path / "runtime")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        status, headers, body = _request(server, "/")
        assert status == 200
        assert "text/html" in headers["Content-Type"]
        assert b"Asset Command Center" in body
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_empty_file_can_be_fingerprinted_and_preserved(tmp_path):
    server = HAKUMADIServer(("127.0.0.1", 0), tmp_path / "runtime")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        status, _, body = _request(server, "/api/ingest", {"asset": ("empty.dat", b"")})
        assert status == 200
        result = json.loads(body)
        assert result["asset"]["filename"] == "empty.dat"
        assert result["asset"]["bytes"] == 0
        assert len(result["asset"]["sha256"]) == 64
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
