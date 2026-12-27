# HAKUMADI

HAKUMADI v0.2 is a local-first creator asset intake and provenance core with shared Python, CLI, and optional MCP interfaces. It preserves submitted originals, fingerprints exact bytes with SHA-256, records assets in SQLite, signs canonical attestations with Ed25519, and writes machine-readable receipts.

## Install

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e '.[test,mcp]'
pytest
```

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

Both interfaces delegate to `core.application.service.HAKUMADIService`, which calls the existing provenance workflow, fingerprinting, metadata inspection, and receipt verification functions. Cryptographic and registry logic remains in the existing core.

## Trust boundaries

- SHA-256 identifies exact file bytes; it does not prove authorship or detect a watermark.
- The original is copied byte-for-byte into content-addressed storage and never edited by this workflow.
- SQLite is the local registry, not a blockchain.
- Ed25519 signs the canonical attestation. Protect the private key; anyone with it can create signatures attributed to that key.
- A valid signature verifies under the public key embedded in the receipt; it does not independently establish signer identity, legal ownership, or custody.
- Receipt verification and asset-byte verification are separate checks.
- MCP path allowlists reduce accidental exposure but are not an operating-system sandbox. Run the server with least filesystem privilege.
- No watermark detection, ownership adjudication, external publication, wallet, payment, or autonomous worker is implemented by this interface upgrade.

See `docs/` for data flow, receipt semantics, and operational limits.
