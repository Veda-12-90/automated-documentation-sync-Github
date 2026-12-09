from datetime import UTC, datetime

from docsync.approval import MockMaintainerAuthorizer, ReviewService
from docsync.audit import InMemoryAuditStore, AuditEventType
from docsync.change_gate import ArtifactKind, ConfigurableArtifactRegistry, evaluate_change_gate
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
from docsync.validation import MarkdownValidator, LinkCheckValidator
from docsync.webhooks import (
    InMemoryDuplicateDeliveryStore,
    process_push_webhook,
)
from pydantic import SecretStr
import hashlib
import hmac
import json


def signed_payload(secret: str):
    payload = json.dumps(
        {
            "repository": {"full_name": "owner/repository"},
            "ref": "refs/heads/main",
            "before": "1111111111111111111111111111111111111111",
            "after": "2222222222222222222222222222222222222222",
        }
    ).encode("utf-8")
    digest = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
    return payload, f"sha256={digest}"


def test_complete_available_workflow():
    secret = "test-secret"
    payload, signature = signed_payload(secret)
    accepted = process_push_webhook(
        payload=payload,
        event_type="push",
        delivery_id="delivery-1",
        signature_header=signature,
        secret=SecretStr(secret),
        deliveries=InMemoryDuplicateDeliveryStore(),
    )
    assert accepted is not None

    registry = ConfigurableArtifactRegistry()
    registry.register(
        lambda path: ArtifactKind.SOURCE if path.endswith(".py") else None
    )
    gate = evaluate_change_gate(
        [
            ChangedFile(
                repository_full_name="owner/repository",
                ref="refs/heads/main",
                path="src/app.py",
                status="modified",
            )
        ],
        registry,
    )
    assert gate.should_enqueue_analysis

    job_id = deterministic_analysis_job_id(
        "owner/repository",
        "refs/heads/main",
        "2222222222222222222222222222222222222222",
    )
    queue = MockJobQueue()
    from docsync.contracts.jobs import AnalysisJob

    job = AnalysisJob(
        job_id=job_id,
        repository_full_name="owner/repository",
        ref="refs/heads/main",
        commit_sha="2222222222222222222222222222222222222222",
        requested_at=datetime.now(UTC),
    )
    assert queue.enqueue(job, RetryPolicy()) == job_id

    markdown = MarkdownValidator("pass").validate("# Docs")
    links = LinkCheckValidator("pass").validate("[Guide](guide.md)")
    assert markdown.status.value == "passed"
    assert links.status.value == "passed"

    store = InMemoryProposalStore()
    proposal = ProposalRecord(
        proposal_id="proposal-1",
        repository_full_name="owner/repository",
        base_commit_sha="2222222222222222222222222222222222222222",
        patch="--- a/README.md\n+++ b/README.md\n",
        validation=ValidationSnapshot(
            status="passed",
            passed=True,
            results=(),
        ),
    )
    store.save(proposal)
    lifecycle = ProposalLifecycle(store)
    review = ReviewService(
        lifecycle,
        MockMaintainerAuthorizer(authorized_ids=("maintainer",)),
    )
    decision = review.approve(
        "owner/repository",
        "maintainer",
        "proposal-1",
        "2222222222222222222222222222222222222222",
    )
    assert decision.decision == "approved"

    publisher = MockDocumentationPublisher("2222222222222222222222222222222222222222")
    published = publisher.publish(
        PublishingRequest(
            repository_full_name="owner/repository",
            triggering_ref="refs/heads/main",
            branch_name="docs/proposal-1",
            proposal=store.get("proposal-1"),
            commit_message="Update documentation",
            pr_title="Documentation update",
            pr_body="Automated documentation proposal",
        )
    )
    assert published.status.value == "published"

    audit = InMemoryAuditStore()
    audit_event = audit.make_event(AuditEventType.PUBLISHING_APPLIED.value)
    audit.append(audit_event)
    assert len(audit.list_events()) == 1
