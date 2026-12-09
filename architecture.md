# Automated Documentation Sync — High-Level Architecture

## 1. Architecture style and justification

Use a **modular monolith with an asynchronous worker**. Webhook handling, repository analysis, matching, generation, validation, approval, publishing, and auditing remain separate modules in one application codebase. A durable queue separates fast GitHub webhook acknowledgement from potentially slow analysis.

This is simpler to build and operate for a capstone than a microservices architecture, while allowing additional workers to be added and modules to be extracted later if scale or ownership needs change.

Documentation artifacts include Markdown, API references, inline comments/docstrings, and configuration/schema documentation. Updates must not change application behavior or business logic.

## 2. Recommended technology stack

These are recommendations, not existing project choices. The repository currently has no application code or established technology stack.

| Area | Recommendation | Rationale |
|---|---|---|
| Application API and review page | Python 3.12, FastAPI, and a small server-rendered page | Provides a straightforward webhook/control API and a minimal maintainer review surface. |
| GitHub integration | GitHub App and GitHub REST API | GitHub is the approved initial platform; an App supports repository-scoped permissions and installation tokens. |
| Background jobs | Redis and RQ | Keeps webhook handling fast and provides a simple queue/worker model for the capstone. |
| Workflow state and audit | PostgreSQL, with a distinct append-only audit table/schema | Provides persistent proposal state and a separate audit log with restricted write permissions. Specific audit storage remains TBD. |
| Source analysis | Tree-sitter adapters where grammars are available, plus language-agnostic text/path analysis | Enables richer symbol analysis where practical while retaining a fallback for other languages. |
| Documentation validation | Markdown formatting/link tools plus repository-configured checks | Covers the approved validation categories; exact tools remain TBD. |
| Documentation generation | Provider-neutral adapter to an approved private AI runtime | Avoids selecting an AI provider before privacy, hosting, and data-handling constraints are confirmed. |
| Capstone deployment | Docker Compose on organization-approved infrastructure | Runs the API, worker, queue, and database without requiring a distributed platform. |

No public AI provider or external model service is selected. If an approved private generation runtime is unavailable or unconfigured, generation must fail visibly and be audited rather than sending repository content elsewhere or returning a success-shaped fallback.

## 3. Major components and responsibilities

1. **GitHub App and webhook receiver:** Verify webhook signatures, accept push events, identify repository/ref/commit, deduplicate deliveries, and enqueue work.
2. **Job queue and worker:** Process analysis asynchronously with idempotency, bounded retries, and explicit terminal failure states.
3. **Repository fetcher:** Use short-lived GitHub App installation tokens to fetch the triggering commit, changed files, and relevant documentation into an isolated temporary workspace.
4. **Documentation-only source-change gate:** Classify changed files and hunks, including recognized inline comments/docstrings. Skip and audit commits that contain only documentation changes; enqueue analysis when non-documentation source-code changes are present.
5. **Change classifier and documentation matcher:** Identify source changes and relate them to documentation using configured overrides and automatic inference. Treat inline comments/docstrings as documentation artifacts.
6. **Outdated/missing-documentation detector:** Compare changed source context with matched documentation and identify possible gaps.
7. **AI generation adapter:** Send only necessary context to the approved private runtime and return a structured proposed patch and explanation. The generator has no GitHub write or command-execution tools.
8. **Validation engine:** Check formatting, links, available repository documentation checks, and that source-file edits are limited to recognized comment/docstring spans, in a disposable, isolated environment.
9. **Proposal store and review page:** Persist proposal/workflow state, show the diff and validation results, and accept maintainer decisions after verifying identity and repository permissions.
10. **GitHub publisher:** After approval and a freshness check, create a documentation branch, commit the approved patch, and open a PR targeting the triggering branch.
11. **Audit recorder:** Append the required lifecycle events separately from Git history. Ordinary workflow roles cannot update or delete historical events.

## 4. GitHub integration and commit detection

Install a GitHub App with only the permissions needed to receive repository events, read repository contents, verify maintainer permissions, create a branch/commit after approval, and open a PR.

Receive `push` events for all branches. Verify the GitHub webhook signature before accepting an event. Deduplicate deliveries and use a job idempotency key based on repository, ref, and commit SHA so webhook retries do not create duplicate analyses. Source-file identification rules are TBD and should be configurable rather than hard-coded to one language.

Before queuing documentation analysis, inspect the commit diff to distinguish source-code changes from documentation-only changes. Documentation-only commits—including changes limited to inline comments/docstrings and generated documentation commits—are recorded as skipped and do not enter the analysis/generation pipeline. Commits containing both documentation-only edits and source-code changes proceed based on the source changes. Use configured language adapters to classify comment/docstring hunks for the languages present in each repository. If a language or changed hunk cannot be classified, record and surface a classification failure rather than sending it to generation or silently reporting it as verified.

## 5. Documentation analysis and matching mechanism

Apply repository mapping overrides as explicit guidance for source-to-document relationships. Otherwise, rank candidate documentation using:

- Changed-file paths, names, and directory/module proximity.
- Links and references between source and documentation.
- Extracted identifiers and symbols where a parser is available.
- Generic text/path signals as a fallback.
- Inline comments and docstrings identified within source files.

Use Tree-sitter adapters for richer symbol relationships where grammars are available; retain language-agnostic analysis for other source files. Keep matching evidence and uncertainty visible in the proposal. Exact scoring, file classification, and rules for deciding that documentation is outdated remain TBD; the architecture does not assume semantic certainty.

## 6. AI-based documentation generation

Use a provider-neutral interface so the system can connect only to an approved private or organization-approved runtime without coupling analysis to a vendor. Give the generator only the changed source, selected relevant documentation, and necessary repository configuration.

Require structured output containing a patch, rationale, and affected files. Reject malformed or out-of-scope output. Treat repository content as untrusted input, and do not give the model repository-write or command-execution tools. If the approved private runtime is unavailable or rejects a request, fail visibly and record the failure. Never fall back to an unapproved external AI service or present a success-shaped result. The provider/runtime, model, and specific data-handling constraints remain TBD.

## 7. Validation engine

Run formatting and link checks, followed by existing repository documentation checks where available. Validate the proposed diff in a disposable workspace before it is eligible for approval.

Constrain generated patches to documentation artifacts. In source files, allow changes only within recognized comment/docstring spans; reject changes to executable statements, expressions, signatures, decorators, defaults, control flow, configuration values, or other application/business logic. Use language-aware parsing where available. If the system cannot establish that a source-file edit is comment/docstring-only, validation fails and the patch cannot be applied. Approval does not waive this validation rule.

Run repository-provided commands only when configured and within an isolated environment with time and resource limits; do not execute arbitrary repository scripts in the privileged API process. Report pass, fail, and skipped results explicitly. A validation failure blocks approval/application until a valid proposal is produced or the failure is resolved.

## 8. Human approval workflow

Present a unified diff and generation/validation details in a review surface linked from GitHub. The recommended MVP is a small authenticated review page. Authenticate reviewers with GitHub and verify repository-maintainer authority for every decision.

Record approval or rejection and reviewer identity. Approval authorizes application; rejection ends the proposal. This approval step is distinct from any later PR review or merge process. The review surface remains an architectural decision to confirm.

## 9. Separate documentation branch and PR creation

Do not create a documentation branch or commit the proposed patch before the required maintainer approval. On approval, re-check that the proposal’s source commit is still current for the triggering ref. If newer commits have arrived, mark the proposal stale, block application, and regenerate it.

If the proposal is current, create a uniquely named branch from the triggering branch, commit the approved documentation patch, and open a PR back to that triggering branch. Branch naming is TBD. Repository branch protection and normal merge policy remain in effect; PR merge is distinct from approval to apply the proposal.

## 10. Audit logging and retention

Maintain both Git history and a separate audit log. Audit events are append-only and record:

- Source change analyzed.
- Documentation proposal generated.
- Validation results.
- Approval or rejection and reviewer.
- Applied change and resulting branch/commit.
- Failures and skipped updates.

Use append-only logical audit events in a dedicated database table/schema, separate from workflow state and Git history. The normal application role may append events but must not update or delete historical events; restrict audit-log access using separate database permissions. Record corrections as new events rather than altering prior records. If retention policy requires archival or deletion, perform it through a separate privileged maintenance role/process, not normal application workflows. Applied documentation is also represented in Git. Retain audit records according to the organization’s retention policy. The audit store, schema, access controls, retention enforcement, and proposal-artifact retention are TBD.

## 11. Security and privacy

- Process source code and documentation only within private or organization-approved infrastructure; do not send content to a public AI service.
- Verify webhook signatures and use short-lived GitHub App installation tokens with least-privilege permissions.
- Protect credentials with the deployment’s approved secret store; the specific service is TBD.
- Restrict approval/rejection to verified repository maintainers.
- Isolate temporary checkouts and validation. Treat repository files and model output as untrusted, and do not grant the generator write or command-execution access.
- Restrict access to proposal diffs and audit records. Normal workflow roles cannot modify or delete audit history; use a separate privileged role for retention operations. As a data-minimization recommendation, avoid retaining source content in audit events unless an approved policy requires it.

## 12. Error handling and scalability

- Acknowledge valid webhooks quickly and process them asynchronously.
- Use idempotency keys and bounded retries with backoff for transient GitHub/network failures.
- Record exhausted or permanent failures explicitly; surface failures and skipped checks in review status and the audit log.
- Handle GitHub rate limits with backoff and prevent duplicate branch/PR creation.
- Skip documentation-only commits before the analysis/generation pipeline to prevent generated documentation updates from causing unnecessary processing loops; record the skip in the audit log.
- Process changed files and matched documentation incrementally rather than rescanning the entire repository for every commit.
- Scale by adding workers and controlling per-repository concurrency.
- Run validation with time/resource limits and mark proposals stale when newer commits supersede their source.

The five-minute proposal turnaround is a target, not a measurable guarantee until repository-size limits and the private generation runtime are defined. The “any repository size” goal also needs capacity targets.

## 13. End-to-end data flow

1. A commit is pushed to any branch.
2. GitHub sends a signed push webhook. The receiver verifies and deduplicates it.
3. A source-change gate inspects the diff. If it contains only documentation changes, including comment/docstring-only changes, record a skipped event and stop. Otherwise, queue analysis for the non-documentation source-code changes.
4. A worker fetches the commit and relevant documentation into an isolated workspace.
5. The classifier and matcher identify source changes and related documentation using inference and repository overrides.
6. The detector flags outdated or missing documentation and requests a patch from the approved private generation adapter. If that runtime is unavailable, fail visibly and audit the failure without using an unapproved provider.
7. The validation engine checks applicable documentation and verifies source-file edits are limited to recognized comments/docstrings; it records pass/fail/skipped results.
8. A valid proposal and diff are presented to a maintainer; the lifecycle is audited.
9. On rejection, append the decision event. On approval, check whether newer source commits made the proposal stale; if stale, invalidate it and regenerate.
10. If still current, create a documentation branch, commit the approved patch, open a PR, and append the branch/commit audit event.

## 14. Architecture diagrams

### Component and data-flow view

```mermaid
flowchart LR
    Dev[Developer] --> GH[GitHub repository]
    GH -->|Signed push event: all branches| Hook[GitHub App webhook receiver]
    Hook --> Gate[Documentation-only source-change gate]
    Gate -->|Non-documentation source change| Queue[(Redis job queue)]
    Gate -->|Docs-only: skip| Audit[(Append-only audit log)]
    Queue --> Worker[Analysis worker]
    Worker -->|Fetch commit and docs| GHAPI[GitHub API]
    GHAPI --> Match[Change classifier and documentation matcher]
    Match --> Config[Repository mapping overrides]
    Match --> Detect[Outdated/missing-doc detector]
    Detect --> Gen[Provider-neutral generation adapter]
    Gen --> PrivateAI[Approved private AI runtime]
    Gen --> Validate[Isolated validation engine]
    Validate --> Proposal[Proposal and diff store]
    Proposal --> Review[Authenticated maintainer review]
    Review -->|Approve/reject| State[(Workflow state)]
    Gate --> Audit
    Worker --> Audit
    Validate --> Audit
    Review --> Audit
    Review -->|Approved, still current| Publisher[GitHub publisher]
    Publisher -->|Create docs branch, commit patch, open PR| GH
    Publisher --> Audit
    Audit -.->|Append-only; restricted write and retention roles| Integrity[Audit access controls]
```

### Deployment view

```mermaid
flowchart TB
    GH[GitHub] -->|HTTPS webhooks| Ingress[HTTPS ingress]
    Maintainer[Maintainer browser] -->|HTTPS review| Ingress
    subgraph Private[Organization-approved private environment]
        Ingress --> API[FastAPI app: webhook and review]
        API --> Gate[Documentation-only source-change gate]
        Gate -->|Non-documentation source change| Redis[(Redis queue)]
        Gate -->|Docs-only: skip| Audit[(Append-only audit log)]
        API --> DB[(PostgreSQL: workflow state)]
        Redis --> Worker[Worker containers]
        Worker --> Sandbox[Disposable validation workspace]
        Worker --> Model[Private AI runtime: TBD]
        Worker --> DB
        Worker --> Audit
        Audit --> AuditAccess[Append-only permissions; separate retention role]
    end
    API -->|GitHub App API calls| GH
    Worker -->|Fetch repo / create branch / PR after approval| GH
```

## 15. Deployment architecture

For the MVP, deploy the FastAPI webhook/review service, one or more worker containers, Redis, and PostgreSQL on organization-approved private infrastructure. Expose only the HTTPS webhook/review ingress needed by GitHub and maintainers; keep the queue, database, and workers on a private network. Run repository validation in isolated disposable containers. Connect to an AI runtime only if it is approved and hosted within the required processing boundary.

Docker Compose is the simplest capstone deployment recommendation. Hosting environment, ingress/authentication setup, and production scaling model remain TBD.

## MVP versus future enhancements

### MVP

- GitHub App push handling for all branches.
- Modular API and worker with asynchronous processing.
- Configurable documentation mappings and automatic matching.
- Inline comments/docstrings treated as documentation artifacts.
- Documentation-only commit gate with skipped-event auditing.
- Language-agnostic matching with parser adapters where available.
- Provider-neutral adapter for a private generation runtime.
- Visible generation failure with no unapproved external AI fallback.
- Documentation validation and maintainer approval.
- Validation that proposed source-file changes are limited to comments/docstrings and do not change application behavior or business logic.
- New branch, commit, and PR only after approval and freshness checks.
- Append-only audit events with access controls preventing normal application workflows from modifying or deleting history, alongside Git history.
- Private container deployment.

### Future enhancements

- Richer language-specific semantic analysis and ranking.
- Larger-scale queue/database deployment.
- Additional Git providers.
- Advanced reviewer UX, notifications, and operational dashboards.

Future enhancements do not replace or defer the approved MVP requirements.

## Unresolved architectural decisions

- Which private generation runtime/provider and model will be approved?
- What deployment/hosting and ingress model will be used?
- Where will audit records and proposal artifacts be stored, with what access controls and retention enforcement?
- What repository sizes and commit volumes must be supported, and what capacity targets define “any size”?
- What exact file classification, matching, confidence, and outdated-documentation rules will be used?
- What language adapters or configured recognition rules are required to reliably classify inline comments/docstrings and enforce documentation-only diffs for every language in a repository?
- Which review surface will present the patch and capture maintainer approval?
- What branch naming convention and PR merge policy apply?
