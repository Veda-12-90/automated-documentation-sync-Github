"""Authentication interfaces that never expose credential values."""

from datetime import datetime
from typing import Protocol

from pydantic import BaseModel, ConfigDict, SecretStr


class GitHubAccessToken(BaseModel):
    """Short-lived token value with an explicit expiry."""

    model_config = ConfigDict(frozen=True)

    value: SecretStr
    expires_at: datetime


class GitHubTokenProvider(Protocol):
    """Obtains installation-scoped tokens without defining credential storage."""

    def get_installation_token(self, installation_id: str) -> GitHubAccessToken:
        """Return a token for an installation."""
        ...
