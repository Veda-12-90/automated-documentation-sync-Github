import pytest

from docsync.private_runtime import (
    MockPrivateRuntimeAdapter,
    PrivateRuntimeRequest,
    PrivateRuntimeUnavailable,
)


def runtime_request() -> PrivateRuntimeRequest:
    return PrivateRuntimeRequest(
        repository_full_name="owner/repository",
        source_commit_sha="abc123",
        source_context="def example(): return True",
        documentation_context="# Project",
        instruction="Keep documentation accurate.",
    )


def test_mock_private_runtime_returns_output():
    result = MockPrivateRuntimeAdapter(available=True).generate(runtime_request())

    assert result.status == "generated"
    assert result.output == "mock-private-runtime-output"


def test_mock_private_runtime_unavailability_is_visible():
    with pytest.raises(PrivateRuntimeUnavailable, match="unavailable"):
        MockPrivateRuntimeAdapter(available=False).generate(runtime_request())


def test_private_runtime_request_does_not_accept_extra_fields():
    with pytest.raises(ValueError):
        PrivateRuntimeRequest(
            repository_full_name="owner/repository",
            source_commit_sha="abc123",
            source_context="context",
            instruction="instruction",
            provider="external-provider",
        )
