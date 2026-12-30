# HAKUMADI Mini — Commercial Release Candidate

**Version:** 0.1.0  
**Copyright © 2026 Eric Wesley Axelton. All rights reserved.**  
**License:** Proprietary commercial license; see [LICENSE.md](LICENSE.md).

A focused agent skill for calculating and independently verifying SHA-256 file fingerprints.

## Package contents
- `SKILL.md` — agent workflow, safety boundaries, reference implementation, and output contract.
- `scripts/fingerprint.py` — Python-standard-library reference implementation.
- `tests/test_fingerprint.py` — local tests.
- `LICENSE.md` — proprietary commercial license.
- `IP-OWNERSHIP-DECLARATION.md` — claimant's present ownership statement and intent.

## What it does
1. Calculates a SHA-256 digest for a user-selected file.
2. Reports the filename, byte size, algorithm, and full hexadecimal digest.
3. Compares a calculated digest with a user-supplied expected digest.

## What it does not do
It does not prove authorship, ownership, creation time, originality, or legal provenance. It does not create signed receipts, maintain a registry, upload files, or use a blockchain.

## Runtime requirement
The buyer's agent must have a safe local file-access capability and a Python execution tool or equivalent trusted local SHA-256 utility. The skill does not bundle executables, contact remote services, or require API credentials. If the agent cannot access and process the selected file locally, it must explain that limitation rather than claim success. Agensi's packaging and execution model must be validated in its preview/test flow; inclusion of source text does not guarantee the platform will execute it.

## Agensi packaging
Package the skill according to Agensi's current creator documentation. Include the required `SKILL.md` and any supporting text files. Do not include compiled executables or secrets.

## Ownership and licensing
The intended copyright claimant for this release is Eric Wesley Axelton, not Get-It, Got It, Gone! LLC. This package does not record an assignment to the LLC. See the declaration for its scope and limitations. Marketplace buyer permissions remain subject to Agensi's current terms.

## Release status
Release candidate only. This is not a final 1.0.0 release and has not been confirmed live or approved for marketplace publication. Validate Agensi compatibility and review the final ZIP before publishing.
