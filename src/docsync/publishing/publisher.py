"""Stale-safe publishing orchestration boundary."""

from dataclasses import dataclass
from typing import Protocol

from docsync.github.interfaces import GitHubPostApprovalWriter
from docsync.proposals.models import ProposalLifecycleStatus, ProposalRecord

from .models import PublishingResult, PublishingStatus


class PublishingError(RuntimeError):
    pass


class PublishingIdempotencyStore(Protocol):
    def is_published(self, proposal_id: str) -> bool:
        ...

    def mark_published(self, proposal_id: str) -> None:
        ...


class InMemoryPublishingIdempotencyStore:
    def __init__(self) -> None:
        self._published_proposal_ids: set[str] = set()

    def is_published(self, proposal_id: str) -> bool:
        return proposal_id in self._published_proposal_ids

    def mark_published(self, proposal_id: str) -> None:
        self._published_proposal_ids.add(proposal_id)


class CurrentCommitProvider(Protocol):
    def get_current_commit_sha(
        self,
        repository_full_name: str,
        ref: str,
    ) -> str:
        ...


@dataclass(frozen=True)
class PublishingRequest:
    repository_full_name: str
    triggering_ref: str
    branch_name: str
    proposal: ProposalRecord
    commit_message: str
    pr_title: str
    pr_body: str


class DocumentationPublisher:
    """Requires approval and immutable base SHA verification before publication."""

    def __init__(
        self,
        writer: GitHubPostApprovalWriter,
        current_commit_provider: CurrentCommitProvider,
        idempotency_store: PublishingIdempotencyStore | None = None,
    ) -> None:
        self.writer = writer
        self.current_commit_provider = current_commit_provider
        self.idempotency_store = idempotency_store or InMemoryPublishingIdempotencyStore()

    def publish(self, request: PublishingRequest) -> PublishingResult:
        proposal = request.proposal
        if self.idempotency_store.is_published(proposal.proposal_id):
            return PublishingResult(
                status=PublishingStatus.BLOCKED,
                message="Proposal has already been published.",
            )
        if proposal.status != ProposalLifecycleStatus.APPROVED:
            return PublishingResult(
                status=PublishingStatus.BLOCKED,
                message="Only approved proposals can be published.",
            )
        if not proposal.validation.passed:
            return PublishingResult(
                status=PublishingStatus.BLOCKED,
                message="Proposal validation did not pass.",
            )

        current_sha = self.current_commit_provider.get_current_commit_sha(
            request.repository_full_name,
            request.triggering_ref,
        )
        if current_sha != proposal.base_commit_sha:
            return PublishingResult(
                status=PublishingStatus.BLOCKED,
                message="The proposal source commit is stale.",
            )

        try:
            branch = self.writer.create_branch(
                request.repository_full_name,
                request.branch_name,
                request.triggering_ref,
            )
            commit = self.writer.create_commit(
                request.repository_full_name,
                branch.branch_name,
                proposal.patch,
                request.commit_message,
            )
            pull_request = self.writer.create_pull_request(
                request.repository_full_name,
                branch.branch_name,
                request.triggering_ref,
                request.pr_title,
                request.pr_body,
            )
        except Exception as exc:
            raise PublishingError("Mock or GitHub publication failed.") from exc

        self.idempotency_store.mark_published(proposal.proposal_id)
        return PublishingResult(
            status=PublishingStatus.PUBLISHED,
            branch_name=branch.branch_name,
            commit_sha=commit.commit_sha,
            pull_request_number=pull_request.number,
            message="Documentation proposal published.",
        )
