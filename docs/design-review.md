# Automated Documentation Sync — Design Review

**Review date:** 2026-12-09
**Review scope:** Approved requirements and the available high-level architecture
**Reviewed documents:** [`requirements.md`](./requirements.md), [`architecture.md`](../architecture.md)
**Path note:** The requested `docs/architecture.md` does not exist. The available architecture is the repository-root `architecture.md`; that file was reviewed and remains unchanged.

## Executive summary

The architecture covers the main approved workflow: GitHub push detection, matching, generation through an approved private runtime, validation, maintainer approval, branch/PR creation, stale handling, and separate audit events. Several implementation-critical details remain unresolved, especially language adapter coverage, docstring semantics, race-safe stale handling, sandbox isolation, queue recovery, and measurable scale limits.

The initial requirement to support every language present in a repository conflicted with the architecture’s behavior for unclassifiable languages. The approved decision is to allow partial language support and explicitly report unsupported artifacts as skipped. [`requirements.md`](./requirements.md) now reflects that decision. Architecture remediation remains pending separate approval.

## Findings

### DR-01 — Architecture document path mismatch

- **Severity:** Medium
- **Description:** The requested `docs/architecture.md` is absent; the architecture document is at the repository root.
- **Impact:** Review comments or future remediation may target the wrong file, and repository links may point to a nonexistent path.
- **Recommended resolution:** Confirm the root file as canonical or approve moving it to `docs/architecture.md`. Do not maintain divergent copies.
- **Disposition:** Open; the root-level file was reviewed and not moved.

### DR-02 — Language support and classification behavior

- **Severity:** High
- **Description:** The original requirement said all repository languages must be supported, while the architecture stops generation when a language or changed hunk cannot be classified.
- **Impact:** Without a documented policy, coverage and skip behavior are ambiguous.
- **Recommended resolution:** Maintain language adapters and explicitly report unsupported artifacts as skipped. Do not silently omit them or generate an unvalidated update.
- **Disposition:** Decision approved: partial support is allowed, and unsupported artifacts must be reported. The requirements document has been updated. The supported-language inventory and adapter coverage process remain open.

### DR-03 — Docstring edits may change runtime-observable behavior

- **Severity:** High
- **Description:** The architecture permits docstring changes, but docstrings can be read at runtime (for example through `__doc__`) or consumed by frameworks and tools. Restricting a diff to docstring spans does not universally prove that observable behavior is unchanged.
- **Impact:** A documentation edit could alter runtime metadata or framework behavior while passing a source-span check.
- **Recommended resolution:** Define whether runtime-visible documentation metadata may change. Add language-specific checks for framework-consumed docstrings, and reject or escalate ambiguous cases. Validate the guarantee beyond changed-line classification.
- **Disposition:** Open; requires a product/architecture decision.

### DR-04 — Stale-proposal handling has a race window

- **Severity:** High
- **Description:** The architecture checks freshness on approval and states that newer commits make a proposal stale, but does not define immediate invalidation, a complete state machine, or concurrency control between the check and branch/PR creation.
- **Impact:** A proposal could be applied to an outdated base if its branch moves during approval or publication.
- **Recommended resolution:** Pin each proposal to an immutable base SHA; transition pending proposals to stale on newer source events; serialize work per repository/ref; recheck before branch creation and PR publication; never publish stale output.
- **Disposition:** Open.

### DR-05 — Validation sandbox boundaries are incomplete

- **Severity:** High
- **Description:** Repository-provided checks run in an isolated workspace, but network egress, mounted credentials, filesystem permissions, and container teardown are unspecified.
- **Impact:** A malicious repository check could exfiltrate source or credentials, or persist between jobs.
- **Recommended resolution:** Use disposable containers with no network by default, no GitHub/model credentials, least-privilege read-only source mounts, resource limits, and cleanup. Require explicit review/configuration for exceptions.
- **Disposition:** Open.

### DR-06 — GitHub event, diff, and permission details are incomplete

- **Severity:** Medium
- **Description:** The architecture requires diff inspection and least-privilege App permissions but does not specify diff retrieval for multi-commit pushes or truncated payloads, force-push/deleted-ref behavior, exact App permissions, or the reviewer identity flow.
- **Impact:** Changes may be missed or misclassified; excessive permissions increase risk, while insufficient permissions break reading, publishing, or maintainer verification.
- **Recommended resolution:** Define before/after SHA comparison and pagination/truncation handling; specify force-push/deleted-ref behavior; document minimum permissions for repository read, post-approval contents write, PR creation, and permission checks; define how the review UI authenticates and verifies maintainer authority.
- **Disposition:** Open.

### DR-07 — Matching accuracy has no acceptance criteria

- **Severity:** Medium
- **Description:** Matching uses paths, links, and identifiers, but scoring, confidence thresholds, and “outdated” criteria remain TBD.
- **Impact:** False matches or missed documentation can produce misleading proposals and increase reviewer burden.
- **Recommended resolution:** Define evidence shown to reviewers, behavior for low-confidence matches, and a representative evaluation set with acceptable precision/recall.
- **Disposition:** Open.

### DR-08 — Proposal storage and review workflow are not operationally defined

- **Severity:** Medium
- **Description:** A proposal store and authenticated review page are described, but diff storage, access/retention, notification/link flow, decision states, and authentication/session protections remain TBD.
- **Impact:** Reviewers may not retrieve proposals securely or consistently; retries could create inconsistent approval/rejection outcomes.
- **Recommended resolution:** Define proposal states, private artifact storage, access and retention controls, reviewer authentication, and idempotent approval/rejection actions.
- **Disposition:** Open.

### DR-09 — Append-only audit intent needs enforceable role separation

- **Severity:** Medium
- **Description:** The architecture prohibits normal-role update/delete and separates retention operations conceptually, but does not specify database identities/grants, migration ownership, or how privileged retention actions are audited.
- **Impact:** Misconfigured service or migration credentials could rewrite or delete history.
- **Recommended resolution:** Use a dedicated audit-writer identity with INSERT-only rights; deny UPDATE/DELETE to runtime roles; separate retention/admin credentials; record and verify privileged retention actions. Consider tamper-evidence for higher assurance.
- **Disposition:** Open.

### DR-10 — Queue durability and recovery behavior are underspecified

- **Severity:** Medium
- **Description:** Redis/RQ, retries, and terminal failures are recommended, but persistence, acknowledgements, dead-letter handling, replay, and recovery after queue/database outages are not defined.
- **Impact:** A webhook may be acknowledged while its work is lost, or repeated failures may become unrecoverable.
- **Recommended resolution:** Define when a webhook is acknowledged, Redis persistence/backup, retry limits, dead-letter/manual replay, idempotent state transitions, and reconciliation for missed events.
- **Disposition:** Open.

### DR-11 — Five-minute target and unbounded repository scale

- **Severity:** Medium
- **Description:** Requirements set a five-minute review-ready target and call for support across repository sizes, while model latency, API rate limits, repository limits, and worker capacity remain TBD. The architecture correctly notes that the target is not currently guaranteed.
- **Impact:** The turnaround objective cannot be measured or accepted, and large jobs may starve smaller repositories.
- **Recommended resolution:** Define benchmark repository sizes/commit rates, stage latency budgets, maximum in-flight jobs, fairness/concurrency limits, and behavior when the target is exceeded.
- **Disposition:** Open.

### DR-12 — Private-runtime approval and data-handling constraints remain a release dependency

- **Severity:** Medium
- **Description:** The provider-neutral adapter and no-external-fallback behavior are defined, but runtime approval, data retention/logging, model access controls, and private-network boundaries remain unresolved.
- **Impact:** Generation cannot be safely enabled until the organization confirms that repository content remains within its approved processing boundary.
- **Recommended resolution:** Establish a runtime acceptance checklist covering hosting boundary, retention/training policy, access control, logging, and transport/storage protection. Keep visible failure as the only behavior when that runtime is unavailable.
- **Disposition:** Open.

## Coverage against approved requirements

| Requirement area | Architecture coverage | Review result |
|---|---|---|
| Detect source commits on all branches | GitHub push events, deduplication, and a source-change gate | Covered in principle; diff acquisition and edge cases remain open (DR-06). |
| Identify related documentation | Configured overrides and automatic inference | Covered in principle; accuracy criteria remain open (DR-07). |
| Detect outdated/missing docs | Detector and documentation matching | Covered in principle; exact rules and supported-language coverage remain open. |
| Generate suggestions, including missing files | Provider-neutral generation and missing-doc proposals | Covered; depends on runtime approval (DR-12). |
| Validate formatting, links, repository checks, and behavior protection | Validation stage plus source-span guard | Covered in principle; docstring semantics and sandbox boundaries remain open (DR-03, DR-05). |
| Require maintainer approval before applying | Authenticated review page and maintainer check | Covered in principle; authentication and operational details remain open (DR-06, DR-08). |
| Apply changes on a new branch and open a PR | GitHub publisher after approval and freshness check | Covered; stale race handling remains open (DR-04). |
| Maintain Git history and a separate lifecycle audit log | Git plus append-only audit events | Covered in principle; enforcement details remain open (DR-09). |
| Five-minute target, all-size intent, best-effort availability | Target and constraints are acknowledged | Not measurable until scale and capacity bounds are defined (DR-11). |
| Private/organization-approved processing | Private runtime boundary; no external fallback | Covered in principle; runtime-specific approval and handling remain open (DR-12). |

## Missing design detail (not additional approved requirements)

- Precise source/diff acquisition and behavior for multi-commit pushes, force pushes, and deleted refs.
- Per-language support inventory and a safe classification result for unsupported artifacts.
- A measurable matching-quality and outdated-documentation evaluation method.
- Proposal artifact persistence, access, retention, and a concrete reviewer authentication flow.
- Race-safe stale transitions and branch/PR publication semantics.
- Durable queue recovery and a validation sandbox with explicit network/credential restrictions.
- Concrete audit database grants and privileged retention controls.
- Capacity limits and stage-level latency budgets for the five-minute target.

## Contradictions and unresolved decisions

- **Language coverage:** The previous “all languages” wording conflicted with failure on unclassifiable languages. This was resolved by approval to allow partial support and explicitly skip/report unsupported artifacts; the requirements document now reflects this.
- **Docstring semantics:** No-behavior-change is not fully defined for runtime-visible docstring metadata (DR-03).
- **Scale and turnaround:** Any-size support and a five-minute target need bounded workload assumptions (DR-11).
- **Audit retention:** Append-only history and organizational retention are compatible only when any archive/purge is performed outside normal application workflows with separate privileged access (DR-09).
- **Artifact path:** The requested `docs/architecture.md` is absent; the current architecture is at repository root (DR-01).

## Potential implementation blockers

1. Define language-adapter coverage and unsupported-artifact handling.
2. Resolve docstring runtime semantics and enforce source behavior protection.
3. Approve a private AI runtime and its data-handling conditions.
4. Define GitHub App permissions, reviewer authentication, and diff edge cases.
5. Specify proposal storage/review states and race-safe stale handling.
6. Configure validation sandbox isolation and durable queue recovery.
7. Define audit database roles, retention controls, and scale/latency targets.

## Review disposition

Findings were presented for human review. The language-coverage decision is to allow partial support and explicitly report unsupported artifacts as skipped. The requirements document was updated accordingly. This review document records the remaining findings and open decisions; the architecture document has not been modified as part of this review.
