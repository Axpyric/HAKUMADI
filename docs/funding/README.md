# HAKUMADI — Funding & Commercialization Brief

**Status:** Working draft for partner, accelerator, and non-dilutive funding conversations  
**Product stage:** Early prototype / pre-commercial validation  
**Repository:** [Axpyric/HAKUMADI](https://github.com/Axpyric/HAKUMADI)

## Executive summary

HAKUMADI is a local-first provenance and evidence system for creator assets. Its initial workflow preserves an original file, calculates a SHA-256 fingerprint, records structured metadata in a local SQLite registry, and produces a cryptographically signed receipt.

The product is designed to help creators and small teams maintain verifiable records about digital assets as those assets move between devices, collaborators, tools, and distribution channels.

HAKUMADI does not claim that a hash proves authorship, that a signature establishes legal ownership, or that a local registry is a blockchain. It provides technical evidence that can support later review.

## Problem

Digital creative work routinely passes through editing tools, AI services, collaborators, storage systems, and distribution platforms. During those transitions, creators can lose reliable answers to basic questions:

- Which exact file was preserved?
- When and through which workflow was it recorded?
- Which metadata and attestations accompanied it?
- Has the file changed since the recorded fingerprint was created?
- Can a reviewer independently verify the receipt?

Existing storage and distribution workflows do not necessarily provide a creator-controlled, portable evidence record across all of these systems.

## Initial solution

The current prototype establishes a local evidence foundation:

1. Preserve submitted originals without modifying their bytes.
2. Calculate a SHA-256 fingerprint.
3. Record the asset in a local SQLite registry.
4. Create a canonical attestation and sign it with Ed25519.
5. Write a machine-readable receipt that can be independently checked.

The current implementation is intentionally bounded. See [README.md](../../README.md) for implemented guarantees and limitations.

## Initial customer hypothesis

The first customer segment to validate is independent creators and small creative businesses managing valuable libraries of audio, video, image, and project files.

Potential later segments include:
- Creative agencies and production teams.
- Digital-asset archives and rights-management workflows.
- AI-assisted content production teams.
- Organizations that need auditable intake records for digital evidence.

These are target segments to test, not validated customer commitments.

## Differentiation hypothesis

HAKUMADI's intended differentiation is a creator-controlled, local-first evidence workflow that combines original preservation, deterministic fingerprints, structured provenance records, and portable cryptographic receipts.

The product should remain useful without requiring a blockchain, a custodial account, or mandatory cloud upload.

## Commercialization and licensing strategy

The recommended direction is **hybrid / open-core**, implemented cautiously:

- Keep the current HAKUMADI source repository without a new license until ownership, contributor rights, and third-party code boundaries are verified. Its public visibility is not a secrecy control and does not itself grant a general open-source reuse license.
- Consider releasing stable interfaces, protocol specifications, interoperability tools, or selected SDK components under MIT or Apache-2.0 after rights and dependency review.
- Keep future hosted services, enterprise administration, managed integrations, and other differentiated commercial modules under separate proprietary terms where appropriate.
- Preserve existing MIT and Apache-2.0 licenses in other portfolio repositories. Do not retroactively relicense those projects or replace upstream notices without documented authority.
- Treat music, lyrics, artwork, datasets, trademarks, and customer information as separate rights categories; a software license does not grant rights to those materials.

This is a proposed portfolio strategy, not a completed legal determination. No license is being added or changed by this funding brief.

## Development priorities

1. Make the existing intake and verification workflow reproducible.
2. Establish regression tests and continuous integration.
3. Strengthen signing-key identity, receipt-to-event linkage, and append-only event history.
4. Document threat boundaries, recovery, and privacy behavior.
5. Run structured creator pilots and measure workflow reliability.
6. Evaluate optional integrations only after the local evidence core is dependable.

## Funding use

Funding would support a milestone-based validation program:

- Engineering: reliability, test coverage, key management, event history, and recovery.
- Security: threat modeling, independent review, and remediation.
- Product: creator workflow research, usability, and pilot support.
- Operations: infrastructure, legal/accounting setup, and partner development.

A planning envelope of **$50,000–$150,000** may be evaluated for a staged program. It is not a committed budget, grant award, valuation, or forecast. A detailed budget should be tied to quotes, staffing assumptions, and the scope of each milestone before submission.

## Evidence required before stronger claims

The team should gather:
- Reproducible test results from a clean environment.
- A working demonstration using representative creator files.
- Documented key-loss and recovery behavior.
- Independent security review findings and remediation status.
- Pilot feedback, usage metrics, and willingness-to-pay evidence.
- A clear intellectual-property and contributor-rights record.

## What HAKUMADI does not claim today

- A hash proves authorship or ownership.
- A valid signature proves the signer is the legal creator.
- The local SQLite registry is a blockchain or immutable external ledger.
- The prototype detects every watermark, edit, copy, or AI-generated asset.
- Integrations, customers, revenue, certifications, or security audits exist unless separately documented.

## Contact and next steps

Use this brief as a starting point for accelerator, grant, and technical-partner conversations. Replace planning assumptions with verified company details, named owners, a validated budget, and measured pilot results before external submission.
