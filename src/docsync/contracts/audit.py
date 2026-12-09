"""Append-only audit event contract."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from .common import ContractModelConfig


class AuditEvent(BaseModel):
    """Normalized audit event data."""

    model_config = ContractModelConfig

    event_id: str = Field(min_length=1)
    event_type: str = Field(min_length=1)
    occurred_at: datetime
    subject_id: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)
