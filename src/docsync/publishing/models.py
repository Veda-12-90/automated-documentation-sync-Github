"""Publication result models."""

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class PublishingStatus(str, Enum):
    PUBLISHED = "published"
    BLOCKED = "blocked"
    FAILED = "failed"


class PublishingResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: PublishingStatus
    branch_name: str | None = None
    commit_sha: str | None = None
    pull_request_number: int | None = None
    message: str
