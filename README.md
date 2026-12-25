# HAKUMADI

HAKUMADI v0.1 is a local-first creator asset intake and provenance core. It preserves the submitted original, fingerprints its exact bytes with SHA-256, records the asset in SQLite, signs a canonical attestation with Ed25519, and writes a machine-readable receipt.

## Quick start

```bash
python -m venv .venv
. .venv/bin/activate          # Windows: .venv\\Scripts\\activate
pip install -e '.[test]'
pytest
python -m apps.command_center.cli init --home ./var
python -m apps.command_center.cli ingest ./your-track.wav --home ./var
python -m apps.command_center.cli verify ./var/receipts/<receipt-id>.json
```

The default home directory is `./var`. Originals, database, signing key, and receipts are runtime data and are intentionally excluded from Git.

## Guarantees and boundaries

- SHA-256 identifies exact file bytes; it does not prove authorship or detect a watermark.
- The original is copied byte-for-byte into content-addressed storage and never edited by this workflow.
- SQLite is the local registry, not a blockchain.
- Ed25519 signs the canonical attestation. Protect the private key; anyone with it can create signatures attributed to that key.
- No watermark detection, ownership adjudication, external publication, wallet, payment, or autonomous worker is implemented in v0.1.
- Receipt verification checks signature validity and consistency of the receipt's asset hash. It does not establish legal ownership.

## Architecture

`apps/command_center` exposes the CLI. `core` coordinates intake, hashing, registry, provenance, and receipts. `protocol` defines canonical records and signed envelopes. `security` owns key generation and scoped permission primitives. `storage` handles durable local data. `workers` contains opt-in analysis adapters; v0.1 metadata extraction is deliberately conservative.

See `docs/` for the data flow and threat boundaries.

## Funding and commercialization

The project includes a working-draft funding brief, milestone roadmap, and use-of-funds template. These documents distinguish current prototype capabilities from proposed work and planning assumptions.

- [Funding and commercialization brief](docs/funding/README.md)
- [Milestone plan](docs/funding/milestone-plan.md)
- [Use-of-funds template](docs/funding/use-of-funds-template.md)

These materials are drafts for review. They do not represent validated customer demand, awarded funding, audited security claims, or completed milestones.
