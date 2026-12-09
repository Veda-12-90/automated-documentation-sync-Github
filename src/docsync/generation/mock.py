"""Deterministic test double for provider-neutral generation."""

from enum import Enum

from .models import GenerationRequest, GenerationResult, GenerationStatus


class MockGenerationBehavior(str, Enum):
    GENERATED = "generated"
    UNAVAILABLE = "unavailable"
    TIMEOUT = "timeout"
    FAILED = "failed"
    MALFORMED = "malformed"
    OUT_OF_SCOPE = "out_of_scope"


class DeterministicDocumentationGenerator:
    """No-provider test implementation with explicit failure behavior."""

    def __init__(
        self,
        *,
        behavior: MockGenerationBehavior = MockGenerationBehavior.GENERATED,
    ) -> None:
        self.behavior = behavior

    def generate(self, request: GenerationRequest) -> GenerationResult:
        if self.behavior in (
            MockGenerationBehavior.UNAVAILABLE,
            MockGenerationBehavior.TIMEOUT,
        ):
            rationale = (
                "The approved private generation runtime timed out."
                if self.behavior == MockGenerationBehavior.TIMEOUT
                else "The approved private generation runtime is unavailable."
            )
            return GenerationResult(
                status=GenerationStatus.UNAVAILABLE,
                rationale=rationale,
            )
        if self.behavior in (
            MockGenerationBehavior.FAILED,
            MockGenerationBehavior.MALFORMED,
        ):
            return GenerationResult(
                status=GenerationStatus.FAILED,
                rationale="The generation request failed or returned malformed output.",
            )
        if self.behavior == MockGenerationBehavior.OUT_OF_SCOPE:
            return GenerationResult(
                status=GenerationStatus.FAILED,
                rationale="The generated patch was outside documentation scope.",
            )

        documentation_path = request.documentation_path or "docs/new-documentation.md"
        patch = (
            "--- a/{0}\n"
            "+++ b/{0}\n"
            "@@\n"
            "-Documentation update placeholder\n"
            "+Documentation update placeholder\n"
        ).format(documentation_path)
        return GenerationResult(
            status=GenerationStatus.GENERATED,
            patch=patch,
            rationale="Deterministic test proposal.",
            affected_files=(documentation_path,),
        )
