"""Private runtime interfaces."""

from typing import Protocol

from .models import PrivateRuntimeRequest, PrivateRuntimeResult


class PrivateRuntimeUnavailable(RuntimeError):
    """Raised when the approved private runtime cannot process a request."""


class PrivateRuntimeAdapter(Protocol):
    """Boundary for an organization-approved private runtime."""

    def generate(self, request: PrivateRuntimeRequest) -> PrivateRuntimeResult:
        """Generate through the configured private runtime; never fall back."""
        ...
