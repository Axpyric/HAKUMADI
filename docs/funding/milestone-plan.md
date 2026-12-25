# HAKUMADI Milestone Plan

This roadmap separates implemented capabilities from proposed work. Dates and budgets should be assigned only after estimating effort and confirming available resources.

## Gate 0 — Reproducible baseline

**Objective:** Establish a trustworthy picture of the current prototype.

Deliverables:
- Clean-install instructions verified on supported Python versions.
- Full test suite result captured in CI.
- Example ingest and receipt-verification demonstration.
- Dependency inventory and supported-platform statement.
- Known limitations and open defects register.

Exit criteria:
- A new contributor can install, test, ingest, and verify using documented commands.
- Test results are reproducible from a clean checkout.

## Gate 1 — Evidence-chain integrity

**Objective:** Ensure each receipt is tied to a traceable lifecycle event.

Deliverables:
- Explicit event identifiers and receipt linkage.
- Signing-key identity and key-rotation policy.
- Verification rules for legacy receipts.
- Append-only event history with tamper-evident sequencing.
- Tests for missing events, duplicate events, invalid signatures, and altered assets.

Exit criteria:
- Invalid or incomplete evidence chains fail closed with actionable errors.
- Legacy behavior is documented and covered by tests.

## Gate 2 — Recovery and operational resilience

**Objective:** Make asset and evidence recovery understandable and testable.

Deliverables:
- Backup and restore procedure.
- Signing-key backup and loss policy.
- Asset lifecycle states and transition rules.
- Recovery drill with documented results.
- Explicit separation of recoverable originals, metadata, and signing authority.

Exit criteria:
- A documented recovery drill succeeds in a clean environment.
- Key loss does not silently create a false claim of continuity or identity.

## Gate 3 — Creator pilot

**Objective:** Validate the problem, workflow, and willingness to pay.

Deliverables:
- Consent-based pilot protocol.
- Small representative dataset across supported media types.
- Usability interviews and task-completion measurements.
- Reliability, processing-time, and failure-rate metrics.
- Pricing and packaging experiments.

Exit criteria:
- Pilot results are recorded, including negative findings.
- Product priorities are based on observed creator needs rather than assumptions.

## Gate 4 — Independent review and partner readiness

**Objective:** Prepare for responsible deployment and external evaluation.

Deliverables:
- Threat model and data-flow diagrams.
- Independent security assessment.
- Remediation log and retest evidence.
- Privacy and data-retention documentation.
- Integration specifications and partner demo.

Exit criteria:
- Critical findings are resolved or explicitly risk-accepted by an accountable owner.
- Public product claims match verified capabilities.

## Measurement framework

Track at minimum:
- Clean-install success rate.
- Ingest success and failure rates.
- Receipt verification pass/fail rates.
- Recovery drill success.
- Median ingest and verification time by file size.
- Pilot task-completion rate.
- Creator-reported usefulness and willingness to pay.
- Open security findings by severity and remediation state.

Do not publish target metrics as achieved results. Establish baselines first, then set targets.
