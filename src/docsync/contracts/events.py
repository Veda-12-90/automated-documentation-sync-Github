"""GitHub webhook event contracts."""

from datetime import datetime

from pydantic import BaseModel, Field

from .common import ContractModelConfig


class GitHubWebhookEvent(BaseModel):
    """Normalized webhook event data, without webhook transport behavior."""

    model_config = ContractModelConfig

    delivery_id: str = Field(min_length=1)
    repository_full_name: str = Field(min_length=1)
    ref: str = Field(min_length=1)
    commit_sha: str = Field(min_length=1)
    occurred_at: datetime
