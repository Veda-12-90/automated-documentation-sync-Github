"""Approve/reject workflow guards."""

from dataclasses import dataclass

from docsync.proposals.lifecycle import (
    ProposalApprovalError,
    ProposalLifecycle,
)

from .authorization import AuthorizationDecision, MaintainerAuthorizer


class ReviewDecisionError(RuntimeError):
    pass


@dataclass(frozen=True)
class ReviewDecision:
    decision: str
    reviewer_identity: str
    proposal_id: str


class ReviewService:
    """Verifies authorization before invoking the existing proposal lifecycle."""

    def __init__(
        self,
        lifecycle: ProposalLifecycle,
        authorizer: MaintainerAuthorizer,
    ) -> None:
        self.lifecycle = lifecycle
        self.authorizer = authorizer

    def approve(
        self,
        repository_full_name: str,
        reviewer_identity: str,
        proposal_id: str,
        current_commit_sha: str,
    ) -> ReviewDecision:
        authorization = self.authorizer.authorize(
            repository_full_name,
            reviewer_identity,
        )
        if authorization.decision != AuthorizationDecision.AUTHORIZED:
            raise ReviewDecisionError("Reviewer is not authorized as a repository maintainer.")

        try:
            self.lifecycle.approve(
                proposal_id,
                reviewer_identity,
                current_commit_sha,
            )
        except ProposalApprovalError as exc:
            raise ReviewDecisionError(str(exc)) from exc

        return ReviewDecision(
            decision="approved",
            reviewer_identity=reviewer_identity,
            proposal_id=proposal_id,
        )

    def reject(
        self,
        repository_full_name: str,
        reviewer_identity: str,
        proposal_id: str,
        reason: str | None = None,
    ) -> ReviewDecision:
        authorization = self.authorizer.authorize(
            repository_full_name,
            reviewer_identity,
        )
        if authorization.decision != AuthorizationDecision.AUTHORIZED:
            raise ReviewDecisionError("Reviewer is not authorized as a repository maintainer.")

        self.lifecycle.reject(proposal_id, reviewer_identity, reason)
        return ReviewDecision(
            decision="rejected",
            reviewer_identity=reviewer_identity,
            proposal_id=proposal_id,
        )
