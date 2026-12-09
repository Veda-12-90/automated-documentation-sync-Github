"""Explainable matching models."""

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class MatchStatus(str, Enum):
    MATCHED = "matched"
    AMBIGUOUS = "ambiguous"
    NO_MATCH = "no_match"
    UNSUPPORTED = "unsupported"


class MatchEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    signal: str = Field(min_length=1)
    detail: str = Field(min_length=1)


class SourceDocumentMatch(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    source_path: str = Field(min_length=1)
    documentation_path: str | None = None
    status: MatchStatus
    evidence: tuple[MatchEvidence, ...] = ()
