"""Asynchronous analysis job contracts."""

from datetime import datetime

from pydantic import BaseModel, Field

from .common import ContractModelConfig


class AnalysisJob(BaseModel):
    """Provider-neutral description of an analysis unit."""

    model_config = ContractModelConfig

    job_id: str = Field(min_length=1)
    repository_full_name: str = Field(min_length=1)
    ref: str = Field(min_length=1)
    commit_sha: str = Field(min_length=1)
    requested_at: datetime
