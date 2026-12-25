# HAKUMADI Milestone Plan

This plan runs three workstreams in parallel. They share evidence and review gates, but each can make progress without waiting for the other two to finish. Dates and budgets should be assigned only after estimating effort and confirming available resources.

## Parallel workstreams

### Workstream A — Product engineering

**Objective:** Turn the current prototype into a reproducible, recoverable evidence workflow.

- **A0 — Baseline and compatibility:** clean install, supported Python matrix, CI, CLI demonstration, defect register.
- **A1 — Evidence-chain integrity:** receipt-to-event linkage, stable event identifiers, key identity pinning, rotation/revocation policy, legacy receipt handling, append-only event history.
- **A2 — Recovery:** backup/restore, key-loss behavior, asset lifecycle transitions, recovery drill, failure-state documentation.

### Workstream B — Market and funding validation

**Objective:** Replace product and funding assumptions with external evidence.

- **B0 — Customer discovery:** interview independent creators and small creative teams; record workflows, current alternatives, pain frequency, and willingness to pay.
- **B1 — Positioning:** map alternatives and define a narrow initial use case supported by interview evidence.
- **B2 — Commercial plan:** build lean/base/expanded budgets, 12–18 month operating assumptions, use-of-funds controls, pricing experiments, and milestone-linked outcomes.
- **B3 — Pilot:** run a consent-based pilot with representative creator assets; measure task completion, reliability, processing time, and repeat use.

### Workstream C — IP, security, and release governance

**Objective:** Establish rights, trust boundaries, and release controls before distribution.

- **C0 — Rights and license map:** verify repository ownership, contributor assignments, upstream notices, third-party assets, and canonical project boundaries.
- **C1 — Supply-chain and security:** dependency/SBOM and license review, vulnerability scan, secret/history review, threat model, data-flow and privacy documentation.
- **C2 — Release controls:** package verification, supported-platform statement, version/changelog policy, checksums, build provenance, security reporting, and independent review.

## Execution order and dependencies

| Stage | Product engineering | Market / funding | IP / security / release |
|---|---|---|---|
| Start now | A0 baseline and CI defect remediation | B0 customer interviews | C0 rights inventory and license map |
| Parallel build | A1 event linkage and key lifecycle design | B1 positioning and alternatives | C1 dependency, secrets, threat-model review |
| Validation | A2 recovery implementation and drills | B2 budget and B3 pilot preparation | C2 packaging and release-control preparation |
| Release decision | A1/A2 exit evidence | Pilot results and credible operating plan | No unresolved critical security/IP blockers |

## Exit gates

### Gate 0 — Reproducible baseline

**Exit criteria:**
- Clean install and tests pass on every declared supported Python version.
- CI result is attached to the exact candidate commit.
- A new contributor can install, test, ingest, and verify using documented commands.
- Known limitations and open defects are recorded.

### Gate 1 — Evidence-chain integrity

**Exit criteria:**
- Every receipt has an explicit, verifiable relationship to its lifecycle event.
- Signing-key identity, rotation, revocation, and legacy receipt behavior are documented and tested.
- Invalid or incomplete evidence chains fail closed with actionable errors.
- Append-only event behavior and tamper-evident sequencing are tested.

### Gate 2 — Recovery and operational resilience

**Exit criteria:**
- Backup and restore succeed in a clean environment.
- Key loss does not silently create a false claim of continuity or identity.
- Lifecycle transitions and unrecoverable states are explicit.
- Recovery drill results are recorded.

### Gate 3 — Customer and commercial validation

**Exit criteria:**
- Pilot results include negative findings and consent/rights records.
- Customer problem, target segment, and willingness-to-pay evidence are documented.
- Budgets and use of funds are tied to measurable deliverables and named owners.
- Forecasts are clearly separated from actual revenue and commitments.

### Gate 4 — Independent review and controlled release

**Exit criteria:**
- Critical security findings are resolved or explicitly risk-accepted by an accountable owner.
- IP ownership and third-party license obligations are reviewed.
- Package, installation, verification, backup, and recovery instructions are tested.
- Public claims match verified capabilities; release notes, checksums, and rollback plan exist.

## Measurement framework

Track at minimum:
- Clean-install success rate by supported Python version and operating system.
- Test pass/fail results by exact commit.
- Ingest success and failure rates.
- Receipt verification pass/fail rates.
- Recovery drill success.
- Median ingest and verification time by file size.
- Customer interview count and recurring pain points.
- Pilot task-completion rate and repeat-use rate.
- Creator-reported usefulness and willingness to pay.
- Open security findings by severity and remediation state.

Do not publish target metrics as achieved results. Establish baselines first, then set targets.
