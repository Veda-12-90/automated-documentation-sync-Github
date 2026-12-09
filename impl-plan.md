# Automated Documentation Sync — Implementation Plan

**Status:** Draft for human review — not approved for implementation
**Baseline:** [`docs/requirements.md`](docs/requirements.md), repository-root [`architecture.md`](architecture.md), and [`docs/design-review.md`](docs/design-review.md)

## 1. Implementation overview

Build the capstone as a modular Python application with a FastAPI control/webhook service and asynchronous RQ workers. GitHub App events identify commits; the system classifies source and documentation changes, matches related documentation, detects likely gaps, creates a proposal through a provider-neutral generation interface, validates it, requests maintainer approval, then creates a documentation branch and PR. Git history and a separately controlled audit log record the lifecycle.

The implementation must preserve the baseline constraints:

- Process repository content only in private or organization-approved infrastructure.
- Do not enable an AI provider until the private runtime and data-handling policy are approved. Do not fall back to an unapproved external provider.
- Skip and report unsupported language artifacts; do not silently omit them.
- Do not apply a proposal before maintainer approval.
- Do not apply a proposal based on a superseded source commit.
- Restrict source-file updates to recognized comment/docstring spans and protect application behavior/business logic.
- Keep audit history append-only for normal application workflows.

This plan does not resolve open design decisions. Tasks that depend on those decisions are explicitly marked blocked or partially blocked below. Copilot is an engineering aid; using Copilot capabilities does not select or authorize the application's runtime AI provider.

## 2. Proposed repository structure

The repository currently contains documentation only; the following is a proposed structure, not a set of files created by this plan.

```text
pyproject.toml
src/
  docsync/
    api/
    config/
    github/
    changes/
    languages/
    matching/
    detection/
    generation/
    validation/
    proposals/
    approval/
    publishing/
    audit/
    worker/
tests/
  unit/
  integration/
  webhook/
  e2e/
  fixtures/
deploy/
  docker-compose.yml
docs/
  requirements.md
  design-review.md
architecture.md
impl-plan.md
```

The architecture document currently lives at repository root; the design review records that `docs/architecture.md` does not exist. Do not move or duplicate it without a separate decision.

## 3. Technology and dependency setup

| Technology | Planned role | Status / constraint |
|---|---|---|
| Python 3.12 | Application and worker runtime | Architecture recommendation. |
| FastAPI | Webhook and review/control API | Architecture recommendation. |
| GitHub App / GitHub REST API | Webhooks, repository reads, maintainer checks, branch/PR operations | Exact App permissions and reviewer identity flow are TBD. |
| Redis | RQ broker/queue | Persistence, acknowledgement, recovery, and deployment settings are TBD. |
| RQ | Background job execution | Retry/dead-letter/replay behavior must be designed; do not assume defaults meet reliability needs. |
| PostgreSQL | Workflow state and separate audit log | Audit location/schema/access/retention decisions remain open. |
| Tree-sitter adapters | Language-aware symbol and comment/docstring parsing where supported | Supported-language inventory is TBD; unsupported artifacts must be reported as skipped. |
| Pytest | Unit, integration, and end-to-end test runner | Requested implementation baseline. |
| Docker Compose | Local/capstone service composition | Production hosting/ingress decision remains TBD. |
| Provider-neutral generation adapter | Boundary to an approved private AI runtime | Implement a test double first. Do not configure an unapproved external provider. |

Dependency versions, GitHub API client package, database driver/migration tooling, Markdown/link checker selection, and private AI runtime are not specified by the baseline. Select and pin them only after the relevant decision is approved; do not add a provider-specific dependency as a default.

## 4. Dependency-ordered implementation phases

| Phase | Focus | Tasks |
|---|---|---|
| 1 | Project foundation and shared configuration | T01–T02 |
| 2 | FastAPI and GitHub event integration | T03–T05 |
| 3 | Asynchronous jobs and repository fetch | T06–T07 |
| 4 | Language artifacts, source-change gate, configuration, and documentation matching | T09, T08, T10–T11 |
| 5 | Gap detection and generation boundary | T12–T13 |
| 6 | Validation, behavior protection, and sandboxing | T14–T15 |
| 7 | Proposal persistence and lifecycle | T16 |
| 8 | Maintainer authentication and decisions | T17 |
| 9 | Stale handling, new branch, and PR publishing | T18 |
| 10 | Audit store and lifecycle event integration | T19 |
| 11 | Integrated testing and security verification | T20 |
| 12 | Deployment readiness | T21 |
| Future | Advanced semantic matching/ranking | T22 (P2; after MVP) |

Audit interfaces and event contracts should be designed early, but production persistence and permissions are gated on the audit decisions in D09.

## 5. Detailed task breakdown

### Phase 1 — Project foundation and shared configuration

#### T01 — Initialize Python project

- **Priority:** P0
- **Dependencies:** None
- **Estimated complexity:** Low
- **Description:** Establish the Python 3.12 package layout, test layout, and dependency-management entry point. Do not add application behavior.
- **Expected deliverables:** `pyproject.toml`, package/test directories, basic local developer commands.
- **Acceptance criteria:** Application package and tests are discoverable; Python version and dependencies are explicit and reproducible; no secrets are committed.
- **Required tests:** Environment/bootstrap check; verify test runner discovers a minimal test.
- **Copilot capability:** Agent Mode for the bounded scaffold after plan approval; Copilot Chat for reviewing dependency choices.

#### T02 — Define settings and shared contracts

- **Priority:** P0
- **Dependencies:** T01
- **Estimated complexity:** Medium
- **Description:** Define typed configuration boundaries and shared event/proposal interfaces without selecting unresolved providers, storage policies, or lifecycle transitions. Establish secret injection through deployment configuration rather than source files.
- **Expected deliverables:** Settings contract, webhook/job/proposal/audit interfaces, configuration documentation.
- **Acceptance criteria:** Missing required settings fail visibly; secrets are not logged; unresolved choices remain configurable decisions rather than defaults.
- **Required tests:** Settings validation tests; secret-redaction/logging tests; contract serialization tests.
- **Copilot capability:** Copilot Chat for design review; Instructions to encode approved repository constraints after they are approved.

### Phase 2 — FastAPI and GitHub event integration

#### T03 — Create FastAPI service shell

- **Priority:** P0
- **Dependencies:** T01, T02
- **Estimated complexity:** Low
- **Description:** Add the API lifecycle, health/readiness endpoints, structured error responses, and webhook route boundary.
- **Expected deliverables:** FastAPI application entry point and API tests.
- **Acceptance criteria:** Service starts with validated configuration; health/readiness does not expose secrets; failures are explicit.
- **Required tests:** Endpoint unit tests; startup/configuration failure tests.
- **Copilot capability:** Agent Mode for implementation; Copilot Chat for reviewing API/error contracts.

#### T04 — Integrate GitHub App authentication and API client

- **Priority:** P0
- **Dependencies:** T02, T03
- **Estimated complexity:** High
- **Description:** Implement GitHub App token acquisition and a client boundary for repository reads, maintainer permission checks, and post-approval writes. Use the minimum approved permissions.
- **Expected deliverables:** GitHub client interface/implementation, token lifecycle handling, permission documentation.
- **Acceptance criteria:** Tokens are short-lived and not logged; read and write operations are separated; missing/insufficient permissions fail explicitly.
- **Required tests:** Mocked API tests for success, rate limits, permission denial, token expiry, and retryable failures.
- **Copilot capability:** Agent Mode for the client after permissions are decided; Custom Agent for a bounded read-only security review.
- **Blocked by:** D06 — exact GitHub App permission set and reviewer identity/permission-check method.

#### T05 — Receive and verify GitHub push webhooks

- **Priority:** P0
- **Dependencies:** T03, T04
- **Estimated complexity:** Medium
- **Description:** Verify webhook signatures, validate event type and repository/ref/commit identifiers, and deduplicate deliveries. Handle supported push payload shapes explicitly.
- **Expected deliverables:** Webhook handler, signature verifier, delivery-idempotency record/interface.
- **Acceptance criteria:** Invalid signatures and unsupported events are rejected; duplicate deliveries do not create duplicate jobs; all-branch push events are accepted.
- **Required tests:** Valid/invalid signature tests, duplicate delivery tests, malformed payload tests, multi-branch webhook tests.
- **Copilot capability:** Agent Mode for implementation; Prompt File for repeatable webhook fixture/test generation; Copilot Chat for edge-case review.
- **Blocked by:** D06 — behavior for multi-commit/truncated pushes, force pushes, deleted refs, and event permissions.

### Phase 3 — Asynchronous jobs and repository change detection

#### T06 — Add Redis/RQ job processing

- **Priority:** P0
- **Dependencies:** T01, T02, T05
- **Estimated complexity:** Medium
- **Description:** Enqueue accepted analysis jobs and process them asynchronously with idempotent job identity, bounded retries, explicit failures, and recoverability.
- **Expected deliverables:** Queue/worker entry point, job status/error contract, local Redis composition.
- **Acceptance criteria:** Webhook processing does not perform long-running analysis inline; duplicate jobs are idempotent; exhausted failures are observable and recoverable according to approved policy.
- **Required tests:** Queue/worker integration tests, duplicate-job tests, retry/failure tests, Redis outage/restart tests.
- **Copilot capability:** Agent Mode for worker scaffolding; Custom Agent for a focused failure-mode review.
- **Blocked by:** D11 — Redis persistence, acknowledgement, retry, dead-letter, replay, and recovery policy.

#### T07 — Fetch commit ranges and changed content

- **Priority:** P0
- **Dependencies:** T04, T05
- **Estimated complexity:** High
- **Description:** Fetch the required commit range and changed files using GitHub API operations. Avoid relying solely on webhook payload file lists. Preserve the triggering ref and immutable base SHA.
- **Expected deliverables:** Repository fetcher and normalized change-set model.
- **Acceptance criteria:** Commit/ref/base metadata is preserved; truncation and unavailable diff conditions are explicit; fetched data is isolated and access-controlled.
- **Required tests:** Mocked API tests for ordinary and multi-commit pushes, truncated responses, force pushes, deleted refs, rate limits, and missing commits.
- **Copilot capability:** Agent Mode; Copilot Chat for GitHub API test-case review.
- **Blocked by:** D06 — exact event-range, force-push, deleted-ref, and truncation policy.

### Phase 4 — Language artifacts, configuration, and matching

#### T09 — Implement artifact adapters and repository mapping configuration

- **Priority:** P0
- **Dependencies:** T01, T02
- **Estimated complexity:** High
- **Description:** Classify Markdown, API references, inline comments/docstrings, and configuration/schema documentation for supported languages; load repository-configured mapping overrides.
- **Expected deliverables:** Adapter interface/initial adapters, config loader/schema, unsupported-artifact reporting.
- **Acceptance criteria:** Supported artifact types are identified; invalid configuration fails visibly; unsupported language artifacts are reported as skipped.
- **Required tests:** Per-adapter fixtures, malformed config tests, override precedence tests, unsupported language tests.
- **Copilot capability:** Skills for repeatable parser/fixture workflows if the team adopts them; Custom Agent for bounded language-specific test design.
- **Blocked by:** D02 — supported language set. D04 — repository config format and source-file classification rules.

#### T08 — Build source/documentation change gate

- **Priority:** P0
- **Dependencies:** T06, T07, T09
- **Estimated complexity:** High
- **Description:** Classify changed files/hunks, treat inline comments/docstrings as documentation artifacts when a language adapter can identify them, skip documentation-only commits, and explicitly report unsupported/ambiguous artifacts.
- **Expected deliverables:** Change classifier, skip/failure outcomes, adapter registry interface.
- **Acceptance criteria:** Documentation-only commits do not enter analysis/generation; mixed commits enqueue non-documentation source changes; unsupported artifacts are explicitly reported and never silently omitted.
- **Required tests:** Source-only, documentation-only, comment/docstring-only, mixed-change, unknown-language, and ambiguous-hunk tests.
- **Copilot capability:** Custom Agent for language-adapter test design; Agent Mode for implementation after language scope is selected.
- **Blocked by:** D02 — supported language inventory and available adapter coverage. Partial support is approved; the concrete support set is not.

#### T10 — Implement source-to-documentation matching

- **Priority:** P1
- **Dependencies:** T07, T08, T09
- **Estimated complexity:** High
- **Description:** Combine explicit mappings with path/name proximity, links/references, and extracted identifiers where available. Return candidate docs with matching evidence; do not hide uncertainty.
- **Expected deliverables:** Matcher module, ranked match results, explainable evidence model.
- **Acceptance criteria:** Configured overrides are applied; matching evidence is returned; low-confidence/unsupported outcomes are explicit and do not silently claim a match.
- **Required tests:** Unit tests for mapping precedence, path/link/symbol matching, ambiguity, and no-match cases; fixture-based matching evaluation.
- **Copilot capability:** Agent Mode for implementation; Custom Agent for a separate, read-only matching-quality review.
- **Blocked by:** D04 — matching signals, confidence handling, and configuration format.

#### T11 — Detect outdated and missing documentation

- **Priority:** P1
- **Dependencies:** T10
- **Estimated complexity:** High
- **Description:** Compare source-change evidence with matched docs, identify missing documentation, and produce structured findings for update or new-file proposals.
- **Expected deliverables:** Detector interface/results and fixtures for outdated, current, and missing cases.
- **Acceptance criteria:** Detector findings include source/doc evidence; missing docs are reported as proposed new-file candidates; uncertainty is explicit.
- **Required tests:** Unit/fixture tests for stale, current, missing, ambiguous, and unsupported-artifact scenarios.
- **Copilot capability:** Copilot Chat for criteria review; Agent Mode for implementation only after detection rules are approved.
- **Blocked by:** D04 — definition of “outdated” and source-to-documentation decision rules.

### Phase 5 — Generation boundary

#### T12 — Implement provider-neutral generation contract and test double

- **Priority:** P0
- **Dependencies:** T02, T11
- **Estimated complexity:** Medium
- **Description:** Define the request/response contract, structured patch format, failure states, and a deterministic test double. Do not configure an external provider.
- **Expected deliverables:** Generation interface, schema validation, mock implementation, failure telemetry contract.
- **Acceptance criteria:** Malformed/out-of-scope output is rejected; provider unavailability is visible; no implicit fallback exists.
- **Required tests:** Contract tests, invalid output tests, timeout/failure tests, assertion that no fallback provider is called.
- **Copilot capability:** Instructions to reinforce no-external-fallback and no-code-behavior-change boundaries; Copilot Chat for contract review.

#### T13 — Connect an approved private AI runtime

- **Priority:** P0
- **Dependencies:** T12
- **Estimated complexity:** High
- **Description:** Implement the adapter for the organization-approved private runtime, with minimal required context and approved data-handling configuration.
- **Expected deliverables:** Runtime adapter, configuration, security/data-flow documentation.
- **Acceptance criteria:** Content remains inside the approved processing boundary; unavailable runtime fails visibly and is audited; unapproved external fallback is impossible by configuration and tests.
- **Required tests:** Adapter contract tests against approved test environment, timeout/network failure tests, data-boundary verification.
- **Copilot capability:** Agent Mode only after runtime approval; Custom Agent for a bounded privacy/security review.
- **Blocked by:** D05 — private runtime/provider, hosting boundary, retention/logging, and model data-handling approval.

### Phase 6 — Validation, behavior protection, and sandboxing

#### T14 — Add documentation validators

- **Priority:** P0
- **Dependencies:** T01, T12
- **Estimated complexity:** Medium
- **Description:** Run Markdown formatting, link checks, and existing repository documentation checks where available. Keep results as pass/fail/skipped with actionable details.
- **Expected deliverables:** Validator interfaces and selected tool integrations.
- **Acceptance criteria:** Applicable checks run before approval; failures are visible and prevent application; unavailable checks are explicitly reported as skipped.
- **Required tests:** Validator unit tests, broken link/format fixtures, repository-check success/failure/skip tests.
- **Copilot capability:** Prompt Files for repeatable validator/test authoring; Agent Mode for implementation.
- **Blocked by:** D10 — exact formatter/link-check tools and policy for external links/repository commands.

#### T15 — Enforce documentation-only patch scope and sandbox checks

- **Priority:** P0
- **Dependencies:** T08, T09, T14
- **Estimated complexity:** High
- **Description:** Reject generated patches that alter executable source, signatures, control flow, configuration values, or business logic. Run repository checks in an isolated environment with approved credentials/network boundaries.
- **Expected deliverables:** Patch-scope validator, isolated check runner, failure reporting.
- **Acceptance criteria:** Only recognized comment/docstring spans may change in source files; ambiguous/unrecognized spans fail closed; repository commands cannot access application credentials or unrestricted network by default.
- **Required tests:** Behavior-change diff rejection, comment/docstring-only acceptance, unsupported-parser rejection, sandbox credential/network-isolation tests.
- **Copilot capability:** Custom Agent for a security-focused read-only review; Agent Mode for implementation after decisions.
- **Blocked by:** D03 — docstring runtime-observable semantics. D02 — language adapter coverage. D10 — sandbox/network/credential policy.

### Phase 7 — Proposal persistence and lifecycle

#### T16 — Implement proposal storage and lifecycle state

- **Priority:** P0
- **Dependencies:** T02, T11, T14, T15
- **Estimated complexity:** High
- **Description:** Persist the proposal diff, base SHA, validation results, reviewer decision, and lifecycle state according to the approved state model and storage policy.
- **Expected deliverables:** Proposal persistence model, state transition service, access control boundary, retention behavior.
- **Acceptance criteria:** A proposal cannot be approved if validation failed or its source is stale; changes are auditable; proposal artifacts are access-controlled.
- **Required tests:** State-transition tests, unauthorized access tests, duplicate decision tests, persistence/recovery tests.
- **Copilot capability:** Agent Mode; Copilot Chat for state-machine review.
- **Blocked by:** D07 — proposal states, artifact storage/retention, and review delivery decision.

### Phase 8 — Maintainer authentication and approval

#### T17 — Implement maintainer review and approve/reject flow

- **Priority:** P0
- **Dependencies:** T04, T16
- **Estimated complexity:** High
- **Description:** Present the patch and validation evidence; authenticate reviewers and verify repository-maintainer status before accepting an approval or rejection.
- **Expected deliverables:** Review surface/API, identity/permission verification, decision events.
- **Acceptance criteria:** Only verified maintainers can decide; rejection ends the proposal and is audited; approval does not bypass validation; no branch/commit is created before approval.
- **Required tests:** Authorized/unauthorized reviewer tests, approve/reject tests, CSRF/session tests, duplicate submission tests.
- **Copilot capability:** Agent Mode; Custom Agent for a bounded authorization review.
- **Blocked by:** D06 — maintainer identity/permission verification. D07 — review surface and delivery method.

### Phase 9 — Stale handling and GitHub publishing

#### T18 — Implement stale-safe branch and PR publishing

- **Priority:** P0
- **Dependencies:** T04, T07, T16, T17
- **Estimated complexity:** High
- **Description:** Invalidate proposals on newer source changes, pin work to the approved base SHA, and after approval create a separate documentation branch, commit the patch, and open a PR to the triggering branch.
- **Expected deliverables:** Stale transition handling, branch/commit/PR publisher, conflict and retry handling.
- **Acceptance criteria:** Stale proposals cannot be applied; branch/PR creation occurs only after approval; branch/commit/PR identifiers are recorded; duplicate delivery does not create duplicate publishing artifacts.
- **Required tests:** Multi-branch publishing, stale-before-approval, source-moves-during-publish, permission/rate-limit failures, duplicate publish attempts.
- **Copilot capability:** Agent Mode for bounded GitHub API work; Custom Agent for concurrency/staleness review.
- **Blocked by:** D06 — GitHub write permissions and ref-event edge cases. D08 — branch naming and race-safe stale/publication semantics.

### Phase 10 — Audit logging

#### T19 — Implement append-only audit persistence and event coverage

- **Priority:** P0
- **Dependencies:** T02, T05, T06, T11, T14, T17, T18
- **Estimated complexity:** High
- **Description:** Persist source-analyzed, proposal-generated, validation, decision/reviewer, applied branch/commit, failure, and skipped events separately from Git history.
- **Expected deliverables:** Audit schema/writer, runtime database roles, retention/privileged maintenance path, event coverage map.
- **Acceptance criteria:** Normal application identities can append but cannot update/delete historical events; corrections are new events; retention follows the approved organizational policy.
- **Required tests:** INSERT-only permission tests; denied UPDATE/DELETE tests; retention-role separation tests; required-event lifecycle tests; audit recovery/integrity tests.
- **Copilot capability:** Custom Agent for a read-only audit-integrity review; Agent Mode for schema/writer implementation.
- **Blocked by:** D09 — audit storage, schema, role grants, and retention enforcement.

### Phase 11 — Integration testing and security verification

#### T20 — Complete integration, security, and end-to-end tests

- **Priority:** P0
- **Dependencies:** T03–T19
- **Estimated complexity:** High
- **Description:** Verify the complete workflow and threat boundaries using GitHub API/webhook mocks or an approved test installation. Do not use production credentials or an unapproved model.
- **Expected deliverables:** Pytest unit/integration/e2e suites, security test results, traceability report.
- **Acceptance criteria:** Every approved acceptance criterion has at least one test; unsupported language paths, privacy failures, approval gates, stale handling, and audit integrity are covered; no test requires an unapproved external AI service.
- **Required tests:** The full strategy in Section 9, including multi-branch, webhook, validation, unsupported-language, security, approval/rejection, stale, audit, and e2e cases.
- **Copilot capability:** Agent Mode for test implementation; Custom Agents for independent security/test review; Copilot Chat for failure triage.
- **Blocked by:** Completion of core tasks and resolution of security-/workflow-critical decisions.

### Phase 12 — Deployment readiness

#### T21 — Prepare Docker Compose and approved deployment

- **Priority:** P1
- **Dependencies:** T03, T06, T13, T16, T19, T20
- **Estimated complexity:** Medium
- **Description:** Package API, worker, Redis, and PostgreSQL for capstone deployment; document approved ingress, secrets, private runtime connectivity, backup, and operational procedures.
- **Expected deliverables:** Docker Compose configuration, deployment/runbook documentation, readiness checks.
- **Acceptance criteria:** Services start and health checks work; private data paths and secrets are configured; production deployment does not enable an unapproved AI runtime.
- **Required tests:** Compose startup/readiness, service restart/recovery, configuration/secrets validation, deployment smoke test.
- **Copilot capability:** Agent Mode for deployment configuration; Copilot Chat for deployment review.
- **Blocked by:** D05 — private AI runtime. D09 — audit storage/retention. D11 — workload/reliability targets. D12 — hosting/ingress model.

### Future phase — Enhancements explicitly outside MVP

#### T22 — Improve semantic matching and ranking

- **Priority:** P2
- **Dependencies:** T20
- **Estimated complexity:** High
- **Description:** Improve language-specific semantic matching/ranking after MVP behavior has been evaluated. Do not introduce additional providers or change approval rules through this task.
- **Expected deliverables:** Evaluation proposal and, if separately approved, incremental matcher enhancements.
- **Acceptance criteria:** Any enhancement is measured against the agreed evaluation set and does not reduce auditability or human control.
- **Required tests:** Matcher regression and evaluation-set tests.
- **Copilot capability:** Custom Agent for bounded evaluation review; Copilot Chat for analyzing test outcomes.
- **Status:** Future; not required for MVP.

## 6. Copilot capability usage

These are recommendations for the development workflow, not runtime dependencies of Automated Documentation Sync. They do not authorize an external AI provider for repository content.

| Capability | Recommended use |
|---|---|
| **Copilot Chat** | Discuss unresolved decisions, review task designs, explain failures, and compare options without silently closing TBDs. |
| **Agent Mode** | After plan approval, implement bounded tasks, run their required tests, and report exact changed files/results. Keep credentials and production access unavailable to coding agents. |
| **Custom Agents** | Use focused, preferably read-only agents for security review, audit-integrity review, language-adapter test design, and matcher-quality review. |
| **Prompt Files** | Reuse prompts for webhook fixture creation, validator test cases, and review checklists. Keep these separate from versioned runtime generation prompts. |
| **Instructions** | Add repository instructions after approval to reinforce privacy boundaries, no external AI fallback, no behavior changes, testing expectations, and human approval gates. |
| **Skills** | Optionally package repeatable workflows for language-adapter testing, security review, or deployment validation if the team’s Copilot environment supports them. |
| **Hooks** | Optionally run deterministic formatting/unit-test checks around agent actions. Hooks are convenience guardrails, not substitutes for CI, authorization checks, sandboxing, or audit controls. |

## 7. Task dependency matrix

| Task | Depends on |
|---|---|
| T01 | — |
| T02 | T01 |
| T03 | T01, T02 |
| T04 | T02, T03 |
| T05 | T03, T04 |
| T06 | T01, T02, T05 |
| T07 | T04, T05 |
| T08 | T06, T07, T09 |
| T09 | T01, T02 |
| T10 | T07, T08, T09 |
| T11 | T10 |
| T12 | T02, T11 |
| T13 | T12 |
| T14 | T01, T12 |
| T15 | T08, T09, T14 |
| T16 | T02, T11, T14, T15 |
| T17 | T04, T16 |
| T18 | T04, T07, T16, T17 |
| T19 | T02, T05, T06, T11, T14, T17, T18 |
| T20 | T03–T19 |
| T21 | T03, T06, T13, T16, T19, T20 |
| T22 | T20 |

## 8. Blocked tasks and decision dependencies

These are decision blockers, not silently chosen defaults.

| Decision ID | Decision required | Blocks |
|---|---|---|
| D01 | Confirm canonical architecture path: root `architecture.md` or `docs/architecture.md`. | Documentation links and final document layout; not core application code. |
| D02 | Define supported-language inventory and adapter coverage. Partial support and explicit skipped reporting are approved; the specific languages are not. | T08, T09, T10, T15; full acceptance testing in T20. |
| D03 | Decide whether runtime-visible docstring metadata may change and how frameworks consuming docstrings are protected. | Safe inline-docstring generation and T15. |
| D04 | Define source-file classification, repository mapping config format, matching confidence, and outdated-documentation criteria. | T07–T11 and meaningful matching acceptance tests. |
| D05 | Approve private AI runtime/provider, hosting boundary, and data retention/logging rules. | Production T13, generation e2e tests, and T21 production deployment. T12 mock/contract work may proceed. |
| D06 | Approve GitHub App permissions, event-range/force-push/deleted-ref behavior, and reviewer identity verification. | Production T04–T05, T07, T17–T18. |
| D07 | Choose review surface, proposal artifact store, lifecycle states, access, and retention. | T16–T17. |
| D08 | Approve branch naming and race-safe stale/publication semantics. | T18. |
| D09 | Select audit store/schema, role grants, privileged retention process, and policy enforcement. | Production T19 and T21. |
| D10 | Select documentation validators and sandbox network/credential policy. | T14–T15. |
| D11 | Define repository-size/commit-volume benchmarks, five-minute latency budgets, Redis durability, retries, and recovery. | Production acceptance for T06, T20, and T21. |
| D12 | Select deployment/hosting and ingress/authentication model. | Production T21. |

Tasks may proceed with mocks or interfaces while decisions are pending, but production integrations and acceptance claims that depend on a decision remain blocked.

## 9. Testing strategy

- **Unit testing:** Pytest for configuration, classification, mapping precedence, matching, outdated/missing detection, generation contracts, validation results, workflow transitions, and audit event composition.
- **Integration testing:** FastAPI, Redis/RQ, PostgreSQL, and GitHub-client boundaries using isolated test services and mocks; verify persistence and recovery.
- **GitHub webhook testing:** Valid/invalid signature, duplicate delivery, unsupported event, malformed payload, multi-commit/truncated event, force push, deleted ref, and GitHub API rate-limit behavior.
- **Multi-branch testing:** Commits on multiple branches, branch-specific base SHAs, branch-targeted PRs, and duplicate events.
- **Documentation validation testing:** Markdown formatting, local/broken links, configured repository checks, missing-doc proposals, and validation pass/fail/skip reporting.
- **Unsupported-language testing:** Confirm unsupported artifacts are explicitly reported and skipped, while supported adapters classify code changes versus comment/docstring-only changes.
- **Security testing:** Webhook authenticity, least-privilege GitHub permissions, maintainer authorization, secret redaction, no external AI fallback, sandbox network/credential isolation, path-scope validation, and unauthorized audit update/delete attempts.
- **Approval/rejection testing:** Maintainer approve/reject, non-maintainer denial, validation failure blocks approval, and idempotent repeated decisions.
- **Stale proposal testing:** New commits before review, during approval/publication, and concurrent worker events; verify stale output cannot be published.
- **Audit integrity testing:** Required event coverage, append-only grants, denied update/delete, privileged retention path, and recovery/integrity checks.
- **End-to-end testing:** Push source change → detect/match → generate with approved test runtime or test double → validate → maintainer decision → branch/PR → audit records. Include docs-only commit skip and private-runtime-unavailable failure cases.

## 10. Security implementation plan

1. Verify signed webhooks and deduplicate deliveries before work is accepted.
2. Use GitHub App installation tokens with only approved permissions; never expose tokens to model prompts, logs, or repository checks.
3. Keep source/doc processing and generation within the approved private boundary. Runtime absence must fail visibly; no external fallback.
4. Treat repository content and model output as untrusted. Enforce patch path/scope validation and prevent model execution or direct GitHub writes.
5. Run configured repository checks in disposable isolated environments with no network or credentials by default; limit filesystem access, CPU, memory, and runtime.
6. Require verified maintainer identity for approval/rejection and re-check authorization on each decision.
7. Give normal runtime roles append-only audit permissions; separate administrative retention credentials and operations.
8. Keep proposal artifacts and audit data access-controlled, with retention aligned to approved organizational policy.
9. Add threat-model and security-test gates before production/private-runtime enablement.

Exact sandbox, secret-store, network, AI-retention, and audit-access choices remain subject to D03/D05/D09/D10.

## 11. Milestones

No calendar dates are assigned because workload, hosting, and provider decisions remain TBD.

| Milestone | Exit condition |
|---|---|
| M1 — Foundation ready | T01–T03 complete; test runner and API shell work locally. |
| M2 — GitHub event path proven | T04–T07 pass webhook and repository-fetch tests using approved test credentials. |
| M3 — Detection/matching baseline | T08–T11 pass supported/unsupported artifact and mapping tests. |
| M4 — Safe proposal pipeline | T12–T16 pass generation-contract, validation, scope-guard, sandbox, and lifecycle tests. |
| M5 — Human-controlled publication | T17–T18 prove maintainer-only decisions, stale prevention, and branch/PR creation after approval. |
| M6 — Auditable end-to-end MVP | T19–T20 pass full lifecycle and audit/security tests. |
| M7 — Approved deployment | T21 deployed only in the approved environment with approved runtime/storage settings. |

## 12. Definition of Done

- Every approved acceptance criterion has traceable implementation and tests.
- All supported language artifacts are classified; unsupported artifacts are explicitly reported and skipped.
- No documentation-only commit enters expensive synchronization processing.
- Generated patches are validated and do not change executable behavior/business logic; unresolved docstring semantics are decided before those edits are enabled.
- The private generation runtime is approved; unavailable-runtime behavior fails visibly and never falls back externally.
- Maintainer approval is verified and precedes branch/commit/PR publication.
- Stale proposals cannot be applied after source changes.
- Audit events cover the required lifecycle and normal runtime identities cannot modify/delete history.
- Security, multi-branch, unsupported-language, validation, recovery, and end-to-end tests pass.
- Performance claims are measured against approved workload bounds; no unverified five-minute or unlimited-scale claim is made.
- Deployment, secrets, network, retention, and audit permissions match approved decisions.
- Human approval of this implementation plan and subsequent implementation authorization are recorded separately.

## 13. Outstanding TBD decisions

The following remain unresolved and must not be inferred from this plan:

1. Canonical architecture document location.
2. Supported-language inventory and adapter coverage.
3. Whether changes to runtime-visible docstring metadata are permitted.
4. Source file/change classification, repository configuration format, matching confidence, and outdated-documentation criteria.
5. Approved private AI runtime/provider and its data-handling controls.
6. GitHub App permission set, multi-commit/force-push/deleted-ref behavior, and maintainer authentication method.
7. Review surface, proposal state machine, diff storage, and proposal retention.
8. Branch naming, concurrency control, and stale-publication semantics.
9. Audit storage/schema, role grants, privileged retention, and retention enforcement.
10. Formatter/link tools and repository-check sandbox/network policy.
11. Repository-size/commit-volume limits, five-minute stage budgets, Redis durability, and recovery policy.
12. Hosting/deployment environment, ingress, and private-network configuration.

## 14. Plan approval

**Implementation plan status:** Approved by the human reviewer on 2026-12-09.
Implementation has not started. No application code has been created as part of this planning deliverable.
