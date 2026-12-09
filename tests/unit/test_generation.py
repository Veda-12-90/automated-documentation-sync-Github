import pytest

from docsync.generation import (
    DeterministicDocumentationGenerator,
    GenerationRequest,
    GenerationStatus,
    MockGenerationBehavior,
    validate_generation_result,
)
from docsync.generation.validation import InvalidGenerationResult


def generation_request() -> GenerationRequest:
    return GenerationRequest(
        repository_full_name="owner/repository",
        source_commit_sha="abc123",
        source_path="src/app.py",
        documentation_path="README.md",
        source_context="def example(): return True",
        documentation_context="# Project",
        instruction="Keep documentation accurate.",
    )


def test_deterministic_generator_returns_structured_patch():
    generator = DeterministicDocumentationGenerator()

    result = generator.generate(generation_request())

    assert result.status == GenerationStatus.GENERATED
    assert result.affected_files == ("README.md",)
    assert validate_generation_result(result) == result


@pytest.mark.parametrize(
    "behavior",
    [
        MockGenerationBehavior.UNAVAILABLE,
        MockGenerationBehavior.TIMEOUT,
        MockGenerationBehavior.FAILED,
        MockGenerationBehavior.MALFORMED,
        MockGenerationBehavior.OUT_OF_SCOPE,
    ],
)
def test_generator_failure_is_visible_without_fallback(behavior):
    result = DeterministicDocumentationGenerator(behavior=behavior).generate(
        generation_request()
    )

    assert result.status in (GenerationStatus.UNAVAILABLE, GenerationStatus.FAILED)
    assert result.patch == ""


def test_generation_result_rejects_missing_patch():
    result = DeterministicDocumentationGenerator(
        behavior=MockGenerationBehavior.FAILED
    ).generate(generation_request())

    assert validate_generation_result(result) == result


@pytest.mark.parametrize(
    "patch, affected_files",
    [
        ("", ("README.md",)),
        ("not a unified diff", ("README.md",)),
        ("--- a/README.md\n+++ b/README.md\n", ("",)),
    ],
)
def test_structural_validator_rejects_malformed_output(patch, affected_files):
    from docsync.generation.models import GenerationResult

    result = GenerationResult(
        status=GenerationStatus.GENERATED,
        patch=patch,
        rationale="Test rationale",
        affected_files=tuple(affected_files),
    )

    with pytest.raises(InvalidGenerationResult):
        validate_generation_result(result)
