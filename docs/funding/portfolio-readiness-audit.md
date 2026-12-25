# Portfolio, licensing, funding, and release-readiness audit

**Audit date:** 2026-12-25  
**Scope:** Repositories visible through the connected Axpyric GitHub account.  
**Method:** Repository root inventory, selected README / LICENSE / package metadata review. This is a documentary triage, not a legal opinion, full source-code audit, or dependency-license scan.

## Executive assessment

The portfolio contains several distinct software projects, two similarly named Horizon repositories, a private LossCents repository, and multiple public repositories with different license choices. The immediate priority is not to add the same license everywhere. The selected direction is a cautious hybrid/open-core portfolio: preserve existing MIT and Apache-2.0 licenses, keep unlicensed projects unlicensed until rights are verified, and selectively open-source future HAKUMADI interfaces or SDK components only after an ownership and dependency review.

HAKUMADI is the strongest candidate for the primary lender-facing product page. At the start of this review, its public repository had no root LICENSE or package license declaration, no CI workflow, and no release/security policy documents in the repository root. This branch has since added CI and a security reporting policy; the license decision remains intentionally open pending rights review. The funding PR does not by itself establish product-release readiness.

## Repository inventory

| Repository | Visibility | Observed license status | Assessment / action |
|---|---|---|---|
| `Axpyric/HAKUMADI` | Public | No LICENSE found; no project license field in `pyproject.toml` | Hybrid/open-core direction selected for planning. Keep this repository unlicensed for now; do not imply that public visibility is secrecy or an open-source grant. Reassess after contributor/third-party rights review and define any future open components separately. |
| `Axpyric/Horizon_Protocol` | Public | Apache-2.0 LICENSE present | License is present. Verify copyright holder, third-party notices, contributor provenance, and that all included code/docs are intended to be under Apache-2.0. |
| `Axpyric/Horizon-Protocol` | Public | No LICENSE found | README contains broad IP-protection language but no standard license. Clarify whether this is a separate product, an archive, or a duplicate of `Horizon_Protocol`. |
| `Axpyric/LossCents` | Private | No LICENSE found in root inventory | Reasonable to keep unlicensed while private and rights are being consolidated. Add a license only when the intended distribution model is decided. |
| `Axpyric/Blueprint-engine` | Public | Apache-2.0 LICENSE present | License present; README calls the project open source. Verify all templates, schemas, examples, and dependencies are compatible and properly attributed. |
| `Axpyric/hakumadi-archive` | Public | MIT LICENSE present; copyright names Axpyric | License present. Confirm the repository contains only material the licensor has rights to distribute, especially creative works, lyrics, artwork, and imported metadata. |
| `Axpyric/snippet-engine` | Public | Apache-2.0 LICENSE present | License present. Add/verify copyright and package metadata; inventory any sample audio, lyrics, or other creative inputs separately from software licensing. |
| `Axpyric/Breakdown-Predictor` | Public | MIT LICENSE present; copyright names Axpyric | License present. Confirm dependency and dataset rights before release. |
| `Axpyric/infomercialbot` | Public | MIT LICENSE present; copyright says “autonomous_builder contributors” | **Attribution review required.** Repository README title is also “autonomous_builder”; confirm canonical project name, actual contributors, and rights to all included code before release. |
| `Axpyric/content-ops-starter` | Public | MIT LICENSE names Netlify Templates | Appears to be a third-party starter/template. Preserve upstream license and notices; do not replace the copyright holder with Axpyric. Audit inherited assets, dependencies, and modifications before treating it as a proprietary company asset. |
| `Axpyric/EWA` | Public | Empty repository; no source or LICENSE returned | Decide purpose and intended license before first source commit, or keep private until the product boundary is clear. |
| `Axpyric/Hash_Pipe` | Public | Empty repository; no source or LICENSE returned | Decide purpose and intended license before first source commit, or keep private until the product boundary is clear. |
| `Axpyric/Axpyric-autonomous_builder` | Public | Empty repository; no source or LICENSE returned | Decide whether this is separate from `infomercialbot`; avoid duplicate product identities. |

### Repositories not located in the connected GitHub inventory

`WorkerBuilderRoot` / `workerbuilder_root`, `wb/node`, and `cadence_machine` were not returned as accessible GitHub repositories in this inventory search. Prior project records refer to a local `workerbuilder_root.zip` and a `wb/node` path. Those artifacts need a separate inspection before their license status can be stated.

## Selected portfolio licensing direction

**Decision for planning: hybrid / open-core.** This does not authorize retroactive relicensing or adding a license to HAKUMADI today.

- Preserve existing MIT and Apache-2.0 notices in their respective repositories.
- Keep LossCents private and unlicensed while rights and product boundaries are reviewed.
- Keep HAKUMADI without a new license until authorship, contributions, and dependencies are mapped. Its public repository is visible; an absent license is not a confidentiality mechanism.
- Consider MIT or Apache-2.0 for future stable interfaces, protocol specifications, or SDK components only after a rights review.
- Keep future hosted/managed/enterprise services and proprietary modules under separate reviewed commercial terms where appropriate.
- Preserve upstream license text and notices in forks and templates.

## Licensing principles

1. A public GitHub repository without a license is not thereby open source. Default copyright applies; GitHub's terms still permit viewing and forking on the platform. Do not rely on a missing LICENSE as a secrecy control.
2. Apache-2.0 and MIT both permit broad reuse, including commercial use, subject to their terms. They do not reserve exclusive commercial use of the licensed code for the founder.
3. A license can only be granted by the copyright owner or an authorized licensor. Confirm employee/contractor assignments, collaborator permissions, and imported code rights before applying one.
4. Do not overwrite upstream notices in a fork. Preserve and comply with the upstream license.
5. Software licenses do not automatically license music, lyrics, artwork, trademarks, datasets, or personal information stored in a repository. Treat those assets separately.
6. If a product is intended to remain proprietary, keep its source in a private repository and use reviewed commercial terms. A custom source-available license is not an OSI-approved open-source license.
7. Avoid retroactively changing licenses without reviewing past contributions and distribution history.

## Recommended portfolio structure

- **Primary product:** HAKUMADI — creator asset intake, provenance records, and signed receipts.
- **Supporting protocol / research:** choose one canonical Horizon repository; document whether it is a protocol specification, reference implementation, or separate product.
- **Creative data/archive:** hakumadi-archive — keep software schema licensing separate from rights in stored creative works.
- **Reusable tooling:** Blueprint Engine and snippet-engine — retain their current declared licenses only after confirming ownership and dependency compatibility.
- **Private product development:** LossCents — keep private while architecture, code provenance, and commercialization boundaries are resolved.
- **Third-party starter:** content-ops-starter — clearly label as a customized upstream template, not wholly original company IP.

## HAKUMADI funding-page assessment

### Improvements made on this branch

- Reframed the README around a specific customer problem and current product workflow.
- Added a Mermaid architecture flow.
- Separated implemented capabilities from roadmap items.
- Added explicit evidence boundaries to avoid unsupported authorship, blockchain, or security claims.
- Linked the funding brief, milestone plan, budget template, and this audit.

### Remaining lender-readiness work

- Founder/company one-page profile and verified contact details.
- Clear customer segment and evidence from interviews or pilots.
- Competitive landscape and differentiation supported by facts.
- 12–18 month operating plan with named owners and realistic costs.
- Lean/base/expanded budgets, runway assumptions, and use-of-funds controls.
- Milestone-linked outcomes and measurable KPIs.
- IP ownership schedule: repositories, code authors, dates, third-party components, creative assets, domains, and trademarks.
- Cap table / entity documents and financial records as required by the specific lender or program.
- Demo recording and reproducible clean-install walkthrough.

Do not publish private financial, identity, customer, or account information in a public repository.

## HAKUMADI product-release gate

| Area | Current observation | Required before release |
|---|---|---|
| License / IP | No repository LICENSE or package license metadata | Decide distribution model; verify rights and notices; add matching license and metadata |
| Tests | Four test modules are present | Run full tests on clean supported environments; publish results |
| CI | No `.github` workflow found in root inventory | Add test matrix and required checks |
| Dependencies | `cryptography>=42.0`, pytest test extra; no lockfile observed | Pin or constrain release dependencies; generate SBOM; scan vulnerabilities and licenses |
| Security | `.gitignore` excludes `.env`, `*.pem`, `*.key`, DBs and runtime data | Verify no secrets or user assets are in Git history; threat model; key-loss/recovery tests; independent review |
| Signing identity | Ed25519 receipts are documented | Pin key identity, rotation/revocation, backup and loss behavior; test legacy receipt policy |
| Evidence chain | Receipt verification checks signature and asset hash | Link each receipt to a lifecycle event; add append-only/tamper-evident history |
| Data safety | Local-first workflow documented | Document backup, restore, retention, deletion, and privacy behavior |
| Packaging | `pyproject.toml` defines package and CLI entry point | Verify wheel/sdist installs outside repository; test CLI on supported OS/Python matrix |
| Release process | No changelog/release policy observed in root inventory | Versioning, changelog, signed/tagged release, checksums, build provenance, rollback plan |
| Operations | Prototype CLI | Support policy, known limitations, issue triage, user documentation, and incident process |

## Immediate priority order

1. Verify HAKUMADI ownership, contributor history, dependencies, and boundaries for any future open components.
2. Resolve the Horizon repository duplication and `infomercialbot` attribution mismatch.
3. Repair and pass the declared Python compatibility matrix on clean environments.
4. Complete receipt-to-event linkage, key identity lifecycle, and recovery tests.
5. Run customer discovery and build the demo, pilot evidence, and lender-ready operating budget in parallel.
6. Complete dependency, secrets, security, and third-party rights reviews before tagging a public release.

## External references

- [GitHub: Licensing a repository](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository)
- [OSI: License FAQ](https://opensource.org/faq)
- [GitHub: Dependency review](https://docs.github.com/en/code-security/concepts/supply-chain-security/dependency-review)
- [GitHub: Supply-chain security](https://docs.github.com/en/code-security/concepts/supply-chain-security/supply-chain-security)

---
This audit records observations from the repository state inspected on 2026-12-25. Recheck before external diligence or release because repository contents and permissions can change.
