from datetime import UTC, datetime

import pytest

from docsync.proposals import (
    InMemoryProposalStore,
    ProposalApprovalError,
    ProposalLifecycle,
    ProposalLifecycleStatus,
    ProposalRecord,
    ValidationSnapshot,
)


def proposal(*, passed=True, base_sha="abc123", status=ProposalLifecycleStatus.PENDING):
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


def test_approval_requires_validation_and_current_source():
    store = InMemoryProposalStore()
    lifecycle = ProposalLifecycle(store)
    store.save(proposal())

    approved = lifecycle.approve(
        "proposal-1",
        "maintainer",
        "abc123",
    )

    assert approved.status == ProposalLifecycleStatus.APPROVED
    assert approved.decision.reviewer_identity == "maintainer"
    assert approved.decision.decided_at is not None


def test_failed_validation_cannot_be_approved():
    store = InMemoryProposalStore()
    lifecycle = ProposalLifecycle(store)
    store.save(proposal(passed=False))

    with pytest.raises(ProposalApprovalError, match="failed validation"):
        lifecycle.approve("proposal-1", "maintainer", "abc123")


def test_stale_source_cannot_be_approved_and_marks_proposal_stale():
    store = InMemoryProposalStore()
    lifecycle = ProposalLifecycle(store)
    store.save(proposal())

    with pytest.raises(ProposalApprovalError, match="stale"):
        lifecycle.approve("proposal-1", "maintainer", "def456")

    assert store.get("proposal-1").status == ProposalLifecycleStatus.STALE


def test_explicit_stale_status_cannot_be_approved():
    store = InMemoryProposalStore()
    lifecycle = ProposalLifecycle(store)
    store.save(proposal(status=ProposalLifecycleStatus.STALE))

    with pytest.raises(ProposalApprovalError, match="stale"):
        lifecycle.approve("proposal-1", "maintainer", "abc123")


def test_rejection_records_reviewer_and_reason():
    store = InMemoryProposalStore()
    lifecycle = ProposalLifecycle(store)
    store.save(proposal())

    rejected = lifecycle.reject(
        "proposal-1",
        "maintainer",
        "Documentation wording is incorrect.",
    )

    assert rejected.status == ProposalLifecycleStatus.REJECTED
    assert rejected.decision.reviewer_identity == "maintainer"
    assert rejected.decision.reason == "Documentation wording is incorrect."
