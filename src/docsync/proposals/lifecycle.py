"""Approval guards for validation and source freshness."""

from datetime import datetime

from .models import ProposalLifecycleStatus, ProposalRecord, DecisionMetadata
from .store import ProposalStore


class ProposalApprovalError(RuntimeError):
    pass


class ProposalLifecycle:
    """Enforce the approved baseline without selecting D07 storage or review policy."""

    def __init__(self, store: ProposalStore) -> None:
        self.store = store

    def reject(
        self,
        proposal_id: str,
        reviewer_identity: str,
        reason: str | None = None,
    ) -> ProposalRecord:
        proposal = self.store.get(proposal_id)
        updated = proposal.model_copy(
            update={
                "status": ProposalLifecycleStatus.REJECTED,
                "decision": DecisionMetadata(
                    reviewer_identity=reviewer_identity,
                    decided_at=datetime.now(),
                    reason=reason,
                ),
            }
        )
        self.store.save(updated)
        return updated

    def mark_stale(self, proposal_id: str) -> ProposalRecord:
        proposal = self.store.get(proposal_id)
        updated = proposal.model_copy(
            update={"status": ProposalLifecycleStatus.STALE}
        )
        self.store.save(updated)
        return updated

    def approve(
        self,
        proposal_id: str,
        reviewer_identity: str,
        current_commit_sha: str,
    ) -> ProposalRecord:
        proposal = self.store.get(proposal_id)
        if proposal.status == ProposalLifecycleStatus.STALE:
            raise ProposalApprovalError("A stale proposal cannot be approved.")
        if proposal.status != ProposalLifecycleStatus.PENDING:
            raise ProposalApprovalError("Only pending proposals can be approved.")
        if not proposal.validation.passed:
            raise ProposalApprovalError("A proposal with failed validation cannot be approved.")
        if current_commit_sha != proposal.base_commit_sha:
            stale = proposal.model_copy(
                update={"status": ProposalLifecycleStatus.STALE}
            )
            self.store.save(stale)
            raise ProposalApprovalError("The source commit changed; the proposal is stale.")

        updated = proposal.model_copy(
            update={
                "status": ProposalLifecycleStatus.APPROVED,
                "decision": DecisionMetadata(
                    reviewer_identity=reviewer_identity,
                    decided_at=datetime.now(),
                ),
            }
        )
        self.store.save(updated)
        return updated
