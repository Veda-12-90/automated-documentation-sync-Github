from docsync.approval import MockMaintainerAuthorizer, ReviewDecisionError, ReviewService
from docsync.private_runtime import MockPrivateRuntimeAdapter, PrivateRuntimeRequest
from docsync.proposals import (
    InMemoryProposalStore,
    ProposalLifecycle,
    ProposalLifecycleStatus,
    ProposalRecord,
    ValidationSnapshot,
)
from docsync.validation import SandboxPolicy


def test_unapproved_private_runtime_unavailable_is_visible():
    adapter = MockPrivateRuntimeAdapter(available=False)

    try:
        adapter.generate(
            PrivateRuntimeRequest(
                repository_full_name="owner/repository",
                source_commit_sha="abc123",
                source_context="def app(): pass",
                instruction="Update documentation",
            )
        )
        assert False, "Unavailable runtime should fail visibly"
    except Exception as exc:
        assert "unavailable" in str(exc).lower()


def test_secret_redaction_does_not_expose_value():
    from pydantic import SecretStr

    secret = SecretStr("github-secret-value")

    assert "github-secret-value" not in str(secret)
    assert str(secret) == "**********"


def test_sandbox_never_enables_network_or_credentials():
    policy = SandboxPolicy()

    assert policy.network_enabled is False
    assert policy.expose_application_credentials is False
    assert policy.expose_private_runtime_credentials is False


def test_unauthorized_reviewer_cannot_approve():
    store = InMemoryProposalStore()
    store.save(
        ProposalRecord(
            proposal_id="proposal-1",
            repository_full_name="owner/repository",
            base_commit_sha="abc123",
            patch="--- a/README.md\n+++ b/README.md\n",
            validation=ValidationSnapshot(status="passed", passed=True),
        )
    )
    review = ReviewService(
        ProposalLifecycle(store),
        MockMaintainerAuthorizer(authorized_ids=("maintainer",)),
    )

    try:
        review.approve(
            "owner/repository",
            "contributor",
            "proposal-1",
            "abc123",
        )
        assert False, "Unauthorized reviewer should be rejected"
    except ReviewDecisionError:
        pass
