"""Provider-neutral documentation generation contracts."""

from .models import (
    GenerationRequest,
    GenerationResult,
    GenerationStatus,
)
from .interface import DocumentationGenerator
from .mock import DeterministicDocumentationGenerator
from .mock import MockGenerationBehavior
from .validation import validate_generation_result

__all__ = [
    "DeterministicDocumentationGenerator",
    "DocumentationGenerator",
    "GenerationRequest",
    "GenerationResult",
    "GenerationStatus",
    "MockGenerationBehavior",
    "validate_generation_result",
]
