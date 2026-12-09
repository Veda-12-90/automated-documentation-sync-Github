"""Credential-free private-runtime test implementation."""

from .models import PrivateRuntimeRequest, PrivateRuntimeResult
from .adapter import PrivateRuntimeUnavailable


class MockPrivateRuntimeAdapter:
    """Mock private runtime that never performs network or external-provider calls."""

    def __init__(self, *, available: bool = True) -> None:
        self.available = available

    def generate(self, request: PrivateRuntimeRequest) -> PrivateRuntimeResult:
        del request
        if not self.available:
            raise PrivateRuntimeUnavailable(
                "Approved private runtime is unavailable."
            )
        return PrivateRuntimeResult(
            status="generated",
            output="mock-private-runtime-output",
        )
