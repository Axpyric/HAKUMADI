# Receipt format v1

A receipt contains `receipt_version`, `envelope_type`, `attestation`, and an Ed25519 `signature`. The signature covers the UTF-8 canonical JSON bytes of `attestation` (sorted keys, compact separators, no ASCII escaping). The attestation includes the public key used to verify the signature and an asset subject containing its SHA-256 digest.

Verification outcomes must not be over-interpreted: a valid signature means the payload verifies under the embedded public key. A matching asset hash means the supplied file has the same bytes as the attested file. Neither result independently establishes legal authorship or ownership.
