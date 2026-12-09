"""Typed application settings loaded from environment variables."""

from collections.abc import Sequence
import os

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class MissingRequiredSettingsError(RuntimeError):
    """Raised when explicitly required environment settings are absent."""

    def __init__(self, missing_names: Sequence[str]) -> None:
        names = tuple(dict.fromkeys(name.strip() for name in missing_names if name.strip()))
        super().__init__(
            "Missing required settings: " + ", ".join(names)
            if names
            else "Missing required settings"
        )
        self.missing_names = names


class ApplicationSettings(BaseSettings):
    """Generic application settings that do not bind to a provider."""

    model_config = SettingsConfigDict(
        env_prefix="DOCSYNC_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="forbid",
    )

    environment: str = Field(default="development", min_length=1)
    log_level: str = Field(default="INFO", pattern=r"^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$")
    github_webhook_secret: SecretStr | None = Field(default=None)


def load_settings(
    *,
    required_environment_names: Sequence[str] = (),
) -> ApplicationSettings:
    """Load settings and fail visibly when explicitly required values are missing."""

    missing = [
        name
        for name in required_environment_names
        if not name.strip() or not os.environ.get(name)
    ]
    if missing:
        raise MissingRequiredSettingsError(missing)

    return ApplicationSettings()


def redact_value(value: object) -> str:
    """Return a safe display representation for a potentially secret value."""

    del value
    return "[REDACTED]"
