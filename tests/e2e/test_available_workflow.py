from datetime import UTC, datetime
import hashlib
import hmac
import json

from pydantic import SecretStr

from docsync.approval import MockMaintainerAuthorizer, ReviewService
from docsync.audit import AuditEventType, InMemoryAuditStore
from docsync.change_gate import ArtifactKind, ConfigurableArtifactRegistry, evaluate_change_gate
from docsync.contracts.jobs import AnalysisJob
from docsync.github.models import ChangedFile
from docsync.jobs import MockJobQueue, RetryPolicy, deterministic_analysis_job_id
from docsync.proposals import (
    InMemoryProposalStore,
    ProposalLifecycle,
    ProposalRecord,
    ValidationSnapshot,
)
from docsync.publishing import MockDocumentationPublisher
from docsync.publishing.publisher import PublishingRequest
from docsync.webhooks import InMemoryDuplicateDeliveryStore, process_push_webhook


def test_end_to_end_available_mock_workflow():
    webhook_secret = "test-secret"
    payload = json.dumps(
        {
            "repository": {"full_name": "owner/repository"},
            "ref": "refs/heads/feature/docs",
            "before": "1" * 40,
            "after": "2" * 40,
        }
    ).encode("utf-8")
    digest = hmac.new(
        webhook_secret.encode("utf-8"),
        payload,
        hashlib.sha256,
    ).hexdigest()

    accepted = process_push_webhook(
        payload=payload,
        event_type="push",
        delivery_id="e2e-delivery",
        signature_header=f"sha256={digest}",
        secret=SecretStr(webhook_secret),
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
                ref="refs/heads/feature/docs",
                path="src/module.py",
                status="modified",
            )
        ],
        registry,
    )
    assert gate.should_enqueue_analysis

    job_id = deterministic_analysis_job_id(
        "owner/repository",
        "refs/heads/feature/docs",
        "2" * 40,
    )
    queue = MockJobQueue()
    queue.enqueue(
        AnalysisJob(
            job_id=job_id,
            repository_full_name="owner/repository",
            ref="refs/heads/feature/docs",
            commit_sha="2" * 40,
            requested_at=datetime.now(UTC),
        ),
        RetryPolicy(max_attempts=3),
    )

    store = InMemoryProposalStore()
    proposal = ProposalRecord(
        proposal_id="proposal-e2e",
        repository_full_name="owner/repository",
        base_commit_sha="2" * 40,
        patch="--- a/README.md\n+++ b/README.md\n",
        validation=ValidationSnapshot(status="passed", passed=True),
    )
    store.save(proposal)

    lifecycle = ProposalLifecycle(store)
    review = ReviewService(
        lifecycle,
        MockMaintainerAuthorizer(authorized_ids=("maintainer",)),
    )
    review.approve(
        "owner/repository",
        "maintainer",
        "proposal-e2e",
        "2" * 40,
    )

    publisher = MockDocumentationPublisher("2" * 40)
    result = publisher.publish(
        PublishingRequest(
            repository_full_name="owner/repository",
            triggering_ref="refs/heads/feature/docs",
            branch_name="docs/proposal-e2e",
            proposal=store.get("proposal-e2e"),
            commit_message="Update documentation",
            pr_title="Documentation update",
            pr_body="Automated documentation proposal",
        )
    )
    assert result.status.value == "published"

    audit = InMemoryAuditStore()
    audit.append(
        audit.make_event(
            AuditEventType.PUBLISHING_APPLIED.value,
            subject_id="proposal-e2e",
        )
    )
    assert len(audit.list_events()) == 1
