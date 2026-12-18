# HAKUMADI v0.1 architecture

## One-way intake flow

1. Read a user-selected regular file.
2. Compute SHA-256 over exact source bytes.
3. Copy bytes into `home/originals/` under a digest-prefixed name; hash the copy again.
4. Register the canonical asset row in SQLite.
5. Build a versioned attestation with conservative claims (`watermark_status=UNKNOWN`, `ownership_status=NOT_ASSESSED`).
6. Sign canonical JSON with a local Ed25519 key.
7. Write a JSON receipt.

## Trust boundaries

- The local filesystem and local signing key are within the operator's trust boundary.
- A signature proves that the holder of the corresponding private key signed the attestation; it does not prove the signer is the legal creator.
- A SHA-256 digest proves byte identity relative to a known digest; it does not prove creation date, originality, or ownership.
- SQLite is mutable local storage. A later version may add append-only audit events and external anchoring, but v0.1 does not claim tamper-proof storage.
- Original assets are never edited by the workflow. Any future transformation must write a new derivative asset with its own hash and parent reference.

## Deferred interfaces

Watermark extraction requires a documented watermark scheme and a real extractor. External timestamping, IPFS, blockchain anchoring, royalty execution, account recovery, and autonomous agents are separate opt-in modules and are not part of this release.
