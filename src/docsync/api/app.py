"""FastAPI application entry point."""

from collections.abc import Sequence
from datetime import UTC, datetime
import hashlib
import hmac
import json
from uuid import uuid4

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from docsync.approval import MockMaintainerAuthorizer, ReviewDecisionError, ReviewService
from docsync.audit import AuditEventType, InMemoryAuditStore
from docsync.change_gate import ArtifactKind, ConfigurableArtifactRegistry, evaluate_change_gate
from docsync.contracts.jobs import AnalysisJob
from docsync.github.models import ChangedFile
from docsync.jobs import MockJobQueue, RetryPolicy, deterministic_analysis_job_id
from docsync.proposals import (
    InMemoryProposalStore,
    ProposalLifecycle,
    ProposalLifecycleStatus,
    ProposalRecord,
    ValidationSnapshot,
)
from docsync.publishing import MockDocumentationPublisher
from docsync.publishing.publisher import PublishingRequest
from docsync.validation import LinkCheckValidator, MarkdownValidator
from docsync.config.settings import ApplicationSettings, load_settings


class ReviewerDecisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reviewer_identity: str = Field(min_length=1)
    current_commit_sha: str = Field(min_length=1)


class RejectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reviewer_identity: str = Field(min_length=1)
    reason: str | None = None


class PublishingRequestModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    branch_name: str = Field(min_length=1)
    commit_message: str = Field(default="Update documentation")
    pr_title: str = Field(default="Documentation update")
    pr_body: str = Field(default="Automated documentation proposal")
    current_commit_sha: str = Field(min_length=1)
    triggering_ref: str = Field(min_length=1)


class LocalDemoState:
    """Process-local state for a locally runnable MVP demo."""

    def __init__(self) -> None:
        self.deliveries = set()
        self.queue = MockJobQueue()
        self.proposals = InMemoryProposalStore()
        self.lifecycle = ProposalLifecycle(self.proposals)
        self.audit = InMemoryAuditStore()
        self.authorizer = MockMaintainerAuthorizer(
            authorized_ids=("maintainer",)
        )
        self.review = ReviewService(self.lifecycle, self.authorizer)


def create_app(
    *,
    settings: ApplicationSettings | None = None,
    required_environment_names: Sequence[str] = (),
) -> FastAPI:
    """Create the application after validating configuration."""

    app_settings = settings or load_settings(
        required_environment_names=required_environment_names
    )
    application = FastAPI(
        title="Automated Documentation Sync",
        version="0.1.0",
    )
    application.state.settings = app_settings
    application.state.local_demo = LocalDemoState()

    @application.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @application.get("/version")
    def version() -> dict[str, str]:
        return {"version": application.version}

    @application.get("/ready")
    def ready() -> dict[str, str]:
        if application.state.settings is None:
            return JSONResponse(
                status_code=503,
                content={
                    "error": {
                        "code": "not_ready",
                        "message": "Application configuration is not ready.",
                        "details": {},
                    }
                },
            )
        return {
            "status": "ready",
            "environment": application.state.settings.environment,
        }

    @application.post("/webhooks/github")
    async def github_push_webhook(
        request: Request,
        x_github_event: str | None = Header(default=None),
        x_github_delivery: str | None = Header(default=None),
        x_hub_signature_256: str | None = Header(default=None),
    ) -> dict:
        secret = application.state.settings.github_webhook_secret
        if secret is None:
            raise HTTPException(
                status_code=503,
                detail="The local GitHub webhook secret is not configured.",
            )

        payload = await request.body()
        if x_github_event != "push":
            raise HTTPException(status_code=400, detail="Only push events are supported.")
        if not x_github_delivery:
            raise HTTPException(status_code=400, detail="A GitHub delivery ID is required.")
        if not x_hub_signature_256:
            raise HTTPException(status_code=401, detail="Missing webhook signature.")

        expected = hmac.new(
            secret.get_secret_value().encode("utf-8"),
            payload,
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(
            expected,
            x_hub_signature_256.removeprefix("sha256=").strip().lower(),
        ):
            raise HTTPException(status_code=401, detail="Invalid webhook signature.")

        try:
            document = json.loads(payload)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise HTTPException(status_code=400, detail="Malformed webhook payload.") from exc

        try:
            repository = document["repository"]["full_name"]
            ref = document["ref"]
            before_sha = document["before"]
            after_sha = document["after"]
            changed_files_data = document["changed_files"]
        except (KeyError, TypeError) as exc:
            raise HTTPException(
                status_code=400,
                detail="Repository, ref, commit, and changed_files fields are required.",
            ) from exc

        state = application.state.local_demo
        if x_github_delivery in state.deliveries:
            return {"status": "duplicate", "delivery_id": x_github_delivery}
        state.deliveries.add(x_github_delivery)

        changed_files: list[ChangedFile] = []
        try:
            for item in changed_files_data:
                changed_files.append(
                    ChangedFile(
                        repository_full_name=repository,
                        ref=ref,
                        path=item["path"],
                        status=item.get("status", "modified"),
                    )
                )
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(
                status_code=400,
                detail="Each changed_files item requires a path.",
            ) from exc

        registry = ConfigurableArtifactRegistry()
        registry.register(
            lambda path: ArtifactKind.SOURCE
            if path.endswith((".py", ".js", ".ts", ".java", ".go", ".rs"))
            else None
        )
        registry.register(
            lambda path: ArtifactKind.DOCUMENTATION
            if path.endswith((".md", ".markdown", ".rst", ".adoc"))
            else None
        )
        gate = evaluate_change_gate(changed_files, registry)

        if not gate.should_enqueue_analysis:
            state.audit.append(
                state.audit.make_event(
                    AuditEventType.SKIPPED.value,
                    details={
                        "delivery_id": x_github_delivery,
                        "reason": "documentation_only_or_unsupported",
                    },
                )
            )
            return {
                "status": "skipped",
                "delivery_id": x_github_delivery,
                "skipped_artifacts": [
                    artifact.model_dump(mode="json")
                    for artifact in gate.skipped_artifacts
                ],
            }

        job_id = deterministic_analysis_job_id(repository, ref, after_sha)
        job = AnalysisJob(
            job_id=job_id,
            repository_full_name=repository,
            ref=ref,
            commit_sha=after_sha,
            requested_at=datetime.now(UTC),
        )
        state.queue.enqueue(job, RetryPolicy(max_attempts=3))

        state.audit.append(
            state.audit.make_event(
                AuditEventType.SOURCE_CHANGE_ANALYZED.value,
                subject_id=job_id,
                details={"repository": repository, "ref": ref, "commit": after_sha},
            )
        )

        markdown = MarkdownValidator("pass").validate("# Documentation")
        links = LinkCheckValidator("pass").validate("[Guide](guide.md)")
        passed = (
            markdown.status.value == "passed"
            and links.status.value == "passed"
        )
        proposal_id = f"proposal-{uuid4()}"
        proposal = ProposalRecord(
            proposal_id=proposal_id,
            repository_full_name=repository,
            base_commit_sha=after_sha,
            patch="--- a/README.md\n+++ b/README.md\n@@\n-old documentation\n+updated documentation\n",
            validation=ValidationSnapshot(
                status="passed" if passed else "failed",
                passed=passed,
                results=(
                    markdown.model_dump(mode="json"),
                    links.model_dump(mode="json"),
                ),
            ),
        )
        state.proposals.save(proposal)

        state.audit.append(
            state.audit.make_event(
                AuditEventType.PROPOSAL_GENERATED.value,
                subject_id=proposal_id,
                details={"base_commit_sha": after_sha},
            )
        )
        state.audit.append(
            state.audit.make_event(
                AuditEventType.VALIDATION_RESULT.value,
                subject_id=proposal_id,
                details={"passed": passed},
            )
        )

        return {
            "status": "proposal_created",
            "delivery_id": x_github_delivery,
            "job_id": job_id,
            "proposal_id": proposal_id,
        }

    @application.get("/proposals")
    def list_proposals() -> dict:
        state = application.state.local_demo
        return {
            "proposals": [
                proposal.model_dump(mode="json")
                for proposal in state.proposals._records.values()
            ]
        }

    @application.get("/audit")
    def list_audit() -> dict:
        state = application.state.local_demo
        return {
            "events": [
                event.model_dump(mode="json")
                for event in state.audit.list_events()
            ]
        }

    @application.post("/proposals/{proposal_id}/approve")
    def approve_proposal(
        proposal_id: str,
        decision: ReviewerDecisionRequest,
    ) -> dict:
        state = application.state.local_demo
        try:
            state.review.approve(
                state.proposals.get(proposal_id).repository_full_name,
                decision.reviewer_identity,
                proposal_id,
                decision.current_commit_sha,
            )
        except (KeyError, ReviewDecisionError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        state.audit.append(
            state.audit.make_event(
                AuditEventType.APPROVAL.value,
                subject_id=proposal_id,
                details={
                    "reviewer_identity": decision.reviewer_identity,
                    "current_commit_sha": decision.current_commit_sha,
                },
            )
        )
        return {"status": "approved", "proposal_id": proposal_id}

    @application.post("/proposals/{proposal_id}/reject")
    def reject_proposal(
        proposal_id: str,
        decision: RejectionRequest,
    ) -> dict:
        state = application.state.local_demo
        try:
            state.review.reject(
                state.proposals.get(proposal_id).repository_full_name,
                decision.reviewer_identity,
                proposal_id,
                decision.reason,
            )
        except (KeyError, ReviewDecisionError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        state.audit.append(
            state.audit.make_event(
                AuditEventType.REJECTION.value,
                subject_id=proposal_id,
                details={
                    "reviewer_identity": decision.reviewer_identity,
                    "reason": decision.reason,
                },
            )
        )
        return {"status": "rejected", "proposal_id": proposal_id}

    @application.post("/proposals/{proposal_id}/publish")
    def publish_proposal(
        proposal_id: str,
        request: PublishingRequestModel,
    ) -> dict:
        state = application.state.local_demo
        try:
            proposal = state.proposals.get(proposal_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

        publisher = MockDocumentationPublisher(request.current_commit_sha)
        result = publisher.publish(
            PublishingRequest(
                repository_full_name=proposal.repository_full_name,
                triggering_ref=request.triggering_ref,
                branch_name=request.branch_name,
                proposal=proposal,
                commit_message=request.commit_message,
                pr_title=request.pr_title,
                pr_body=request.pr_body,
            )
        )
        if result.status.value == "blocked":
            raise HTTPException(status_code=409, detail=result.message)

        state.audit.append(
            state.audit.make_event(
                AuditEventType.PUBLISHING_APPLIED.value,
                subject_id=proposal_id,
                details={
                    "branch_name": result.branch_name,
                    "commit_sha": result.commit_sha,
                    "pull_request_number": result.pull_request_number,
                },
            )
        )
        return result.model_dump(mode="json")

    @application.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        _request,
        exc: StarletteHTTPException,
    ) -> JSONResponse:
        code = "http_error"
        if exc.status_code == 404:
            code = "not_found"
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": code,
                    "message": str(exc.detail),
                    "details": {},
                }
            },
        )

    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        del exc
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "invalid_request",
                    "message": "The request is invalid.",
                    "details": {},
                }
            },
        )

    return application


app = create_app()
