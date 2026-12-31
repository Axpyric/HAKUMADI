# Distributed Verification Engine — Proposal

**Status:** Experimental architecture skeleton. Not production-ready.

## Purpose

Evaluate claims already recorded by HAKUMADI against referenced evidence.
The engine must not create a second asset registry, identity system, or
provenance ledger.

## Initial verification tasks

- Recompute SHA-256 over supplied bytes and compare with the registered digest.
- Verify existing Ed25519 attestations using trusted public keys.
- Check canonical-record and schema consistency.
- Validate evidence references and parent/derivative links where those records exist.
- Compare independently supplied timestamp receipts when a timestamp provider is configured.
- Report conflicts and missing evidence without converting them into ownership conclusions.

## Distributed workflow

1. HAKUMADI creates a versioned verification job from an existing claim.
2. Workers receive the same immutable job payload and evidence references.
3. Each worker executes the declared ruleset and returns a signed result.
4. A coordinator validates worker identity, signature, job nonce, ruleset version,
   and duplicate submissions.
5. A configurable policy evaluates agreement, disagreement, quorum, and conflicts.
6. A verification receipt records the inputs, worker findings, policy version,
   outcome, and unresolved limitations.

## Consensus is not truth

Consensus only establishes agreement under a stated policy. It does not prove
that source evidence is truthful, that workers are independent, or that a claimant
is the legal owner. Sybil resistance, collusion controls, worker qualification,
appeals, and incentives require separate threat modelling.

## Mining and incentives

Do not introduce proof-of-work mining or token rewards in this skeleton.
First establish that verification tasks are useful, deterministic, reproducible,
and costly to game. Blockchain anchoring is a later adapter and must not replace
the original evidence or local receipt.

## Non-goals

- No live peer-to-peer network.
- No token, wallet, payment, or reward distribution.
- No blockchain transaction or mining implementation.
- No automatic legal ownership determination.
- No automatic attribution score presented as fact.

## Release gates

- Threat model for malicious workers, Sybil identities, collusion, replay, and
  evidence substitution.
- Deterministic test fixtures and reproducibility tests.
- Signed worker-result format and key lifecycle.
- Quorum policy with explicit inconclusive and dispute outcomes.
- Independent security review before network deployment.
