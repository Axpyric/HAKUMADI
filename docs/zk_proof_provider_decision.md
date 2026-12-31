# Zero-Knowledge Proof Provider Evaluation

**Status:** Research note. No proof system selected or implemented.

## HAKUMADI requirement

Zero-knowledge proofs may be used only when a concrete privacy requirement
exists, such as proving that a private value satisfies a published rule without
disclosing the value.

They do not establish that sensor inputs, GPS readings, creator claims, or source
evidence are truthful. They must not replace original evidence, hashes, signatures,
provenance records, or independent attribution review.

## Candidates to evaluate

- STARK-family systems: transparent setup model and hash-based assumptions;
  assess proof size, verifier cost, implementation maturity, and circuit fit.
- Halo2 / IPA configuration: evaluate recursion, implementation maturity,
  circuit ergonomics, and exact setup assumptions.
- PLONK variants: distinguish KZG-based configurations from alternatives;
  document setup and curve dependencies for the exact implementation.
- Groth16: retain as a performance candidate where circuit-specific setup
  and ceremony governance are acceptable.

## Selection criteria

1. Security review and implementation maturity.
2. Explicit cryptographic assumptions and setup requirements.
3. Reproducible verifier behavior and stable proof formats.
4. Circuit fit for the actual statement being proved.
5. Proof generation cost on supported mobile hardware.
6. Verification cost and proof size for backend operation.
7. Key and parameter lifecycle, including rotation and compromise response.
8. Independent test vectors and adversarial testing.

## Decision

Do not standardize on Groth16/BN254 or any other scheme at this stage.
Define a provider interface only after the first concrete privacy statement,
public inputs, private witness, threat model, and supported platforms are specified.
