"""Proposal storage interfaces and a test-only in-memory implementation."""

from typing import Protocol

from .models import ProposalRecord


class ProposalStore(Protocol):
    def get(self, proposal_id: str) -> ProposalRecord:
        ...

    def save(self, proposal: ProposalRecord) -> None:
        ...


class InMemoryProposalStore:
    """Credential-free test implementation; not a production storage policy."""

    def __init__(self) -> None:
        self._records: dict[str, ProposalRecord] = {}

    def get(self, proposal_id: str) -> ProposalRecord:
        try:
            return self._records[proposal_id]
        except KeyError as exc:
            raise KeyError(f"Proposal '{proposal_id}' was not found.") from exc

    def save(self, proposal: ProposalRecord) -> None:
        self._records[proposal.proposal_id] = proposal
