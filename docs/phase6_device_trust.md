# Phase 6 — Device Trust and Location Evidence

**Status:** Interface skeleton only. No platform attestation verifier is implemented.

## Purpose

Add independently verifiable device-integrity evidence to HAKUMADI without
pretending that a Python module can manufacture hardware-backed attestation.

## Trust boundaries

- Android Key Attestation: generated on-device; backend validates certificate
  chain, challenge binding, key properties, attestation extension, security
  level, verified-boot claims, patch levels, and current trust/revocation policy.
- Google Play Integrity: backend validates the provider-issued token through
  Google's documented server flow. Client-parsed verdicts are not trusted.
- Apple App Attest: requires a separate provider and Apple-specific validation.
- Location evidence: freshness, challenge nonce, geofence/rule version, and
  device-key binding are checked separately from device integrity.

## Required behavior

- Reject expired or mismatched challenges.
- Reject replayed nonces and duplicate challenge consumption.
- Distinguish VERIFIED, REJECTED, UNVERIFIED, UNSUPPORTED, and INCONCLUSIVE.
- Record provider, policy version, verification time, and reason codes.
- Never infer physical presence solely from device attestation.
- Never infer hardware security from a client-supplied JSON field.

## Deferred

Actual Android certificate-chain validation, Google Play Integrity integration,
Apple App Attest integration, trust-root rotation/revocation, and location
proof verification require provider-specific fixtures, maintained trust roots,
and security tests. No ZK scheme is selected by this interface.
