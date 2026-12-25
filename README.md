# HAKUMADI
### Creator-controlled evidence for digital assets

**Preserve the original. Fingerprint the bytes. Record the chain of custody. Verify the receipt.**

HAKUMADI is a local-first prototype for recording technical provenance around creative files. It is designed for creators and small teams who need portable evidence about the exact digital assets they preserve and exchange.

<details>
<summary><strong>Current product status</strong></summary>

- **Stage:** early prototype / pre-release
- **Current release target:** v0.1
- **Primary interface:** Python command-line application
- **Local registry:** SQLite
- **File fingerprint:** SHA-256
- **Receipt signing:** Ed25519
- **Cloud dependency:** none required for the documented local workflow

</details>

## The problem

Creative assets move through editing software, AI tools, collaborators, devices, storage systems, and distribution platforms. During those transitions, creators can lose a reliable record of which exact file was preserved and what evidence accompanied it.

HAKUMADI starts with a narrow, testable job: preserve an original file and create a verifiable local record tied to its exact bytes.

## How it works

```mermaid
flowchart LR
    A[Creator file] --> B[Preserve original]
    B --> C[SHA-256 fingerprint]
    C --> D[SQLite asset registry]
    D --> E[Canonical attestation]
    E --> F[Ed25519 signed receipt]
    F --> G[Independent verification]
```

The initial workflow is local-first. It does not require a blockchain, hosted account, or upload of the original file.

## Current capabilities

| Capability | Current implementation |
|---|---|
| Original preservation | Byte-for-byte copy into content-addressed local storage |
| Asset fingerprint | SHA-256 |
| Local registry | SQLite |
| Attestation | Canonical structured record |
| Receipt signature | Ed25519 |
| Verification | Signature and asset-hash consistency checks |
| Interface | Python CLI |

## Quick start

Requires Python 3.10 or newer.

```bash
python -m venv .venv
. .venv/bin/activate          # Windows: .venv\\Scripts\\activate
python -m pip install -e '.[test]'
pytest

python -m apps.command_center.cli init --home ./var
python -m apps.command_center.cli ingest ./your-track.wav --home ./var
python -m apps.command_center.cli verify ./var/receipts/<receipt-id>.json
```

Runtime data is stored under ./var by default. Originals, the local database, signing keys, and receipts are runtime artifacts and should not be committed to the source repository.

## Architecture

- **Command center:** CLI entry points and user workflow.
- **Core:** intake, fingerprinting, registry coordination, provenance, and receipts.
- **Protocol:** canonical records and signed envelopes.
- **Security:** key generation and permission primitives.
- **Storage:** local database and original-file storage.
- **Workers:** opt-in analysis adapters.

See the architecture notes in docs/architecture.md for the current design.

## Evidence boundaries

HAKUMADI is an evidence-recording tool, not an authorship court.

- A SHA-256 digest identifies exact file bytes; it does not prove who created them.
- A valid signature proves that the corresponding private key signed the attestation; it does not independently prove the signer's legal identity.
- SQLite is a local registry, not a blockchain or an externally immutable ledger.
- Receipt verification checks cryptographic consistency; it does not adjudicate copyright or ownership.
- Watermark detection, ownership adjudication, external publication, wallet/payment flows, and autonomous agents are not implemented in v0.1.

These boundaries are intentional. Product claims will expand only when the corresponding capability is implemented and tested.

## Roadmap

1. Reproducible installation, tests, and CI.
2. Receipt-to-event linkage and signing-key identity lifecycle.
3. Append-only event history and tested recovery procedures.
4. Creator pilot with measured reliability and usability.
5. Independent security review and controlled release.

## Funding and commercialization

The funding materials are working drafts for accelerator, grant, and partner discussions. They distinguish existing prototype behavior from proposed work and planning assumptions.

- [Funding and commercialization brief](docs/funding/README.md)
- [Milestone plan](docs/funding/milestone-plan.md)
- [Use-of-funds template](docs/funding/use-of-funds-template.md)
- [Portfolio and release-readiness audit](docs/funding/portfolio-readiness-audit.md)

## Licensing and intellectual property

The selected planning direction is **hybrid / open-core**, but no license is being added to this repository yet. Existing MIT and Apache-2.0 licenses elsewhere in the portfolio will be preserved. Future stable interfaces, protocol specifications, or SDK components may be released under a permissive license after ownership, contributor rights, and dependency review. Commercial services or separately developed enterprise modules may use proprietary terms.

This repository is public and its source is visible; an absent LICENSE is not a secrecy control and does not grant a general open-source reuse license. Before a public product release, the project will document ownership, third-party components, contributor rights, and the final license or commercial terms.

## Project links

- [Source code](https://github.com/Axpyric/HAKUMADI)
- [Funding materials](docs/funding/README.md)
- [Open development work](https://github.com/Axpyric/HAKUMADI/pulls)

**HAKUMADI is pre-release software.** Use test assets until backup, key-recovery, and production security procedures have been independently validated.
