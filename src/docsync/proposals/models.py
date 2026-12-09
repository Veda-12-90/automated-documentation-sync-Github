"""Provider-neutral proposal persistence and decision metadata."""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class ProposalLifecycleStatus(str, Enum):
    PENDING = "pending"
    STALE = "stale"
    APPROVED = "approved"
    REJECTED = "rejected"
    APPLIED = "applied"


class ValidationSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: str = Field(min_length=1)
    passed: bool
    results: tuple[dict, ...] = ()


class DecisionMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    reviewer_identity: str | None = None
    decided_at: datetime | None = None
    reason: str | None = None


class ProposalRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    proposal_id: str = Field(min_length=1)
    repository_full_name: str = Field(min_length=1)
    base_commit_sha: str = Field(min_length=1)
    patch: str = Field(min_length=1)
    validation: ValidationSnapshot
    status: ProposalLifecycleStatus = ProposalLifecycleStatus.PENDING
    decision: DecisionMetadata = Field(default_factory=DecisionMetadata)
