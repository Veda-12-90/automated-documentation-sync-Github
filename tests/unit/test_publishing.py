import pytest

from docsync.proposals import ProposalLifecycleStatus, ProposalRecord, ValidationSnapshot
from docsync.publishing import (
    InMemoryPublishingIdempotencyStore,
    MockDocumentationPublisher,
    PublishingStatus,
)
from docsync.publishing.publisher import PublishingRequest


def proposal(status=ProposalLifecycleStatus.APPROVED, base_sha="abc123", passed=True):
    return ProposalRecord(
        proposal_id="proposal-1",
        repository_full_name="owner/repository",
        base_commit_sha=base_sha,
        patch="--- a/README.md\n+++ b/README.md\n",
        validation=ValidationSnapshot(
            status="passed" if passed else "failed",
            passed=passed,
            results=(),
        ),
        status=status,
    )


def publish_request(proposal_record):
    return PublishingRequest(
        repository_full_name="owner/repository",
        triggering_ref="refs/heads/main",
        branch_name="docs/update-proposal-1",
        proposal=proposal_record,
        commit_message="Update documentation",
        pr_title="Documentation update",
        pr_body="Automated documentation proposal",
    )


def test_only_approved_proposal_can_publish():
    publisher = MockDocumentationPublisher("abc123")

    result = publisher.publish(publish_request(proposal(ProposalLifecycleStatus.PENDING)))

    assert result.status == PublishingStatus.BLOCKED


def test_approved_current_proposal_publishes():
    publisher = MockDocumentationPublisher("abc123")

    result = publisher.publish(publish_request(proposal()))

    assert result.status == PublishingStatus.PUBLISHED
    assert result.branch_name == "docs/update-proposal-1"
    assert result.commit_sha
    assert result.pull_request_number == 1


def test_stale_proposal_cannot_publish():
    publisher = MockDocumentationPublisher("def456")

    result = publisher.publish(publish_request(proposal(base_sha="abc123")))

    assert result.status == PublishingStatus.BLOCKED
    assert "stale" in result.message


def test_duplicate_publish_is_blocked():
    publisher = MockDocumentationPublisher("abc123")
    request = publish_request(proposal())

    first = publisher.publish(request)
    duplicate = publisher.publish(request)

    assert first.status == PublishingStatus.PUBLISHED
    assert duplicate.status == PublishingStatus.BLOCKED
    assert "already been published" in duplicate.message


def test_duplicate_publish_is_blocked_across_publisher_instances():
    state = InMemoryPublishingIdempotencyStore()
    first_publisher = MockDocumentationPublisher("abc123", idempotency_store=state)
    second_publisher = MockDocumentationPublisher("abc123", idempotency_store=state)
    request = publish_request(proposal())

    first = first_publisher.publish(request)
    duplicate = second_publisher.publish(request)

    assert first.status == PublishingStatus.PUBLISHED
    assert duplicate.status == PublishingStatus.BLOCKED


def test_failed_validation_cannot_publish():
    publisher = MockDocumentationPublisher("abc123")

    result = publisher.publish(publish_request(proposal(passed=False)))

    assert result.status == PublishingStatus.BLOCKED
    assert "validation" in result.message
