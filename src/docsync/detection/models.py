"""Detection findings without invented outdated-documentation rules."""

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class DetectionStatus(str, Enum):
    OUTDATED = "outdated"
    CURRENT = "current"
    MISSING = "missing"
    AMBIGUOUS = "ambiguous"
    UNSUPPORTED = "unsupported"


class DetectionFinding(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    source_path: str = Field(min_length=1)
    documentation_path: str | None = None
    status: DetectionStatus
    evidence: tuple[str, ...] = ()
