"""Safe sandbox execution interface without a real process runner."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class SandboxPolicy:
    network_enabled: bool = False
    expose_application_credentials: bool = False
    expose_private_runtime_credentials: bool = False
    read_only_repository: bool = True
    timeout_seconds: int = 60

    def __post_init__(self) -> None:
        if self.network_enabled:
            raise ValueError("Unrestricted network access is not allowed.")
        if self.expose_application_credentials or self.expose_private_runtime_credentials:
            raise ValueError("Sandbox credentials must not be exposed.")
        if self.timeout_seconds < 1:
            raise ValueError("Sandbox timeout must be positive.")


@dataclass(frozen=True)
class SandboxExecutionResult:
    status: str
    message: str


class SandboxExecutionInterface(Protocol):
    def execute(self, validator_id: str) -> SandboxExecutionResult:
        """Execute an explicitly configured validator in a disposable environment."""
        ...
