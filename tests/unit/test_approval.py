import pytest

from docsync.approval import (
    MockMaintainerAuthorizer,
    ReviewDecisionError,
    ReviewService,
)
from docsync.proposals import (
    InMemoryProposalStore,
    ProposalLifecycle,
    ProposalLifecycleStatus,
    ProposalRecord,
    ValidationSnapshot,
)


def proposal(*, passed=True, base_sha="abc123"):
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
    )


def review_service(*, passed=True, authorized=True):
    store = InMemoryProposalStore()
    store.save(proposal(passed=passed))
    lifecycle = ProposalLifecycle(store)
    authorizer = MockMaintainerAuthorizer(
        authorized_ids=("maintainer",) if authorized else (),
    )
    return store, lifecycle, ReviewService(lifecycle, authorizer)


def test_authorized_maintainer_can_approve():
    store, _lifecycle, review = review_service()

    decision = review.approve(
        "owner/repository",
        "maintainer",
        "proposal-1",
        "abc123",
    )

    assert decision.decision == "approved"
    assert store.get("proposal-1").status == ProposalLifecycleStatus.APPROVED


def test_unauthorized_reviewer_is_rejected():
    _store, _lifecycle, review = review_service()

    with pytest.raises(ReviewDecisionError, match="not authorized"):
        review.approve(
            "owner/repository",
            "contributor",
            "proposal-1",
            "abc123",
        )


def test_failed_validation_blocks_approval():
    _store, _lifecycle, review = review_service(passed=False)

    with pytest.raises(ReviewDecisionError, match="failed validation"):
        review.approve(
            "owner/repository",
            "maintainer",
            "proposal-1",
            "abc123",
        )


def test_authorized_reviewer_can_reject():
    store, _lifecycle, review = review_service()

    decision = review.reject(
        "owner/repository",
        "maintainer",
        "proposal-1",
        "Incorrect wording",
    )

    assert decision.decision == "rejected"
    assert store.get("proposal-1").status == ProposalLifecycleStatus.REJECTED


def test_rejection_blocks_unauthorized_reviewer():
    _store, _lifecycle, review = review_service(authorized=False)

    with pytest.raises(ReviewDecisionError, match="not authorized"):
        review.reject(
            "owner/repository",
            "contributor",
            "proposal-1",
        )
