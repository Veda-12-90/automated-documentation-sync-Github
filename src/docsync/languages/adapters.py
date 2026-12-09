"""Interfaces for language-specific artifact classification."""

from enum import Enum
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field


class ArtifactStatus(str, Enum):
    CLASSIFIED = "classified"
    UNSUPPORTED = "unsupported"
    AMBIGUOUS = "ambiguous"


class ArtifactClassification(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    artifact_type: str = Field(min_length=1)
    status: ArtifactStatus
    language: str | None = None
    reason: str


class UnsupportedArtifact(Exception):
    pass


class AmbiguousArtifact(Exception):
    pass


class ArtifactAdapter(Protocol):
    """Adapter boundary; supported languages are registry-configured."""

    language: str

    def classify(self, path: str, content: str | None = None) -> ArtifactClassification:
        ...
