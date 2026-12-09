"""Change classification and gate result models."""

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class ArtifactKind(str, Enum):
    SOURCE = "source"
    DOCUMENTATION = "documentation"
    UNKNOWN = "unknown"


class ArtifactStatus(str, Enum):
    CLASSIFIED = "classified"
    UNSUPPORTED = "unsupported"
    AMBIGUOUS = "ambiguous"


class ClassifiedArtifact(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    path: str = Field(min_length=1)
    kind: ArtifactKind
    status: ArtifactStatus
    reason: str


class ChangeGateResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    should_enqueue_analysis: bool
    artifacts: tuple[ClassifiedArtifact, ...]
    skipped_artifacts: tuple[ClassifiedArtifact, ...]
