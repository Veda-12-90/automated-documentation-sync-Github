"""Structural validation for provider-neutral generation output."""

from .models import GenerationResult, GenerationStatus


class InvalidGenerationResult(ValueError):
    """Raised when provider output does not satisfy the generation contract."""


def validate_generation_result(result: GenerationResult) -> GenerationResult:
    """Reject malformed or incomplete generated patches."""

    if result.status != GenerationStatus.GENERATED:
        return result
    if not result.patch.strip():
        raise InvalidGenerationResult("A generated result must include a patch.")
    if "--- " not in result.patch or "+++ " not in result.patch:
        raise InvalidGenerationResult("The patch must use unified diff headers.")
    if not result.affected_files:
        raise InvalidGenerationResult("A generated result must identify affected files.")
    if not result.rationale.strip():
        raise InvalidGenerationResult("A generated result must include a rationale.")
    for path in result.affected_files:
        if not path or "\n" in path or "\r" in path:
            raise InvalidGenerationResult("Affected file paths must be valid single-line paths.")
    return result
