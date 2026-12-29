# HAKUMADI

HAKUMADI v0.2 is a local-first creator asset intake and provenance core with shared Python, CLI, optional MCP, and local browser interfaces. It preserves submitted originals, fingerprints exact bytes with SHA-256, records assets in SQLite, signs canonical attestations with Ed25519, and writes machine-readable receipts.

## Install

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e '.[test]'
pytest
```

## Browser Command Center

Start the local-only browser interface:

```bash
hakumadi-web --home ./var --host 127.0.0.1 --port 8765
```

Open http://127.0.0.1:8765 on the same device. The interface supports asset intake, signed receipt download, and independent asset-plus-receipt verification. It binds to loopback only and limits uploads to 25 MiB. Do not expose this service to the internet.

See [the browser interface guide](docs/web-command-center.md) for details and security boundaries.

## CLI

```bash
hakumadi init --home ./var
hakumadi status --home ./var
hakumadi inspect ./your-track.wav
hakumadi fingerprint ./your-track.wav
hakumadi ingest ./your-track.wav --home ./var
hakumadi verify ./var/receipts/<receipt-id>.json --asset ./var/originals/<file>
```

## MCP server

The MCP adapter uses stdio. Configure its data directory and filesystem allowlist before launching:

```bash
export HAKUMADI_HOME="$PWD/var"
export HAKUMADI_ALLOWED_ROOTS="$PWD/var:$PWD/assets"
hakumadi-mcp
```

Or launch through the CLI:

```bash
hakumadi serve-mcp --home ./var
```

The MCP server exposes `hakumadi_status`, `hakumadi_inspect`, `hakumadi_fingerprint`, `hakumadi_ingest`, `hakumadi_verify_receipt`, and `hakumadi_verify_asset`. It does not expose arbitrary shell execution, private keys, or generic filesystem write tools. MCP file paths must resolve inside `HAKUMADI_ALLOWED_ROOTS`; if unset, only `HAKUMADI_HOME` is allowed. Ingestion is a write operation and should be granted only to trusted agents.

## Shared application layer

The CLI, MCP, and browser interfaces delegate to `core.application.service.HAKUMADIService`, which calls the existing provenance workflow, fingerprinting, metadata inspection, and receipt verification functions. Cryptographic and registry logic remains in the existing core.

## Trust boundaries

- SHA-256 identifies exact file bytes; it does not prove authorship or detect a watermark.
- The original is copied byte-for-byte into content-addressed storage and never edited by this workflow.
- SQLite is the local registry, not a blockchain.
- Ed25519 signs the canonical attestation. Protect the private key; anyone with it can create signatures attributed to that key.
- A valid signature verifies under the public key embedded in the receipt; it does not independently establish signer identity, legal ownership, or custody.
- Receipt verification and asset-byte verification are separate checks.
- MCP path allowlists and browser loopback binding reduce exposure but are not operating-system sandboxes. Run interfaces with least privilege.
- Metadata extraction is currently limited to filename and filesystem-derived information. Embedded media metadata, watermark detection, ownership adjudication, external publication, wallet, payment, and autonomous worker features are not implemented by this interface upgrade.

See `docs/` for data flow, receipt semantics, and operational limits.
