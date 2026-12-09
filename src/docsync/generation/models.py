"""Structured provider-neutral generation models."""

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class GenerationStatus(str, Enum):
    GENERATED = "generated"
    UNAVAILABLE = "unavailable"
    FAILED = "failed"


class GenerationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    repository_full_name: str = Field(min_length=1)
    source_commit_sha: str = Field(min_length=1)
    source_path: str = Field(min_length=1)
    documentation_path: str | None = None
    source_context: str = Field(min_length=1)
    documentation_context: str = ""
    instruction: str = Field(min_length=1)


class GenerationResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: GenerationStatus
    patch: str = ""
    rationale: str = ""
    affected_files: tuple[str, ...] = ()
