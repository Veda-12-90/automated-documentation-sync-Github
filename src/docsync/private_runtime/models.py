"""Provider-neutral private runtime request and result contracts."""

from pydantic import BaseModel, ConfigDict, Field


class PrivateRuntimeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    repository_full_name: str = Field(min_length=1)
    source_commit_sha: str = Field(min_length=1)
    source_context: str = Field(min_length=1)
    documentation_context: str = ""
    instruction: str = Field(min_length=1)


class PrivateRuntimeResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: str = Field(min_length=1)
    output: str = ""
    error: str | None = None
