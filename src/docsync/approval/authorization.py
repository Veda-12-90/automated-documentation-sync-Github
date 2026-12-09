"""Reviewer authorization interfaces."""

from enum import Enum
from typing import Protocol

from pydantic import BaseModel, ConfigDict


class AuthorizationDecision(str, Enum):
    AUTHORIZED = "authorized"
    UNAUTHORIZED = "unauthorized"


class AuthorizationResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    decision: AuthorizationDecision
    reviewer_identity: str
    repository_full_name: str


class MaintainerAuthorizer(Protocol):
    def authorize(
        self,
        repository_full_name: str,
        reviewer_identity: str,
    ) -> AuthorizationResult:
        """Determine whether a reviewed identity is authorized as a maintainer."""
        ...
