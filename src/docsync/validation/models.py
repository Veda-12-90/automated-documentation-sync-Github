"""Structured documentation validation results."""

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class ValidationStatus(str, Enum):
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"


class ValidationResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    validator_name: str = Field(min_length=1)
    status: ValidationStatus
    message: str
