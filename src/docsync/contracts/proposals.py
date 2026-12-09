"""Documentation proposal contracts."""

from datetime import datetime

from pydantic import BaseModel, Field

from .common import ContractModelConfig


class DocumentationProposal(BaseModel):
    """Provider-neutral documentation proposal data."""

    model_config = ContractModelConfig

    proposal_id: str = Field(min_length=1)
    repository_full_name: str = Field(min_length=1)
    source_commit_sha: str = Field(min_length=1)
    patch: str = Field(min_length=1)
    rationale: str | None = None
    affected_files: tuple[str, ...] = ()
    created_at: datetime
