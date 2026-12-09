"""Provider-neutral generation interface."""

from typing import Protocol

from .models import GenerationRequest, GenerationResult


class DocumentationGenerator(Protocol):
    def generate(self, request: GenerationRequest) -> GenerationResult:
        """Generate a structured proposal through an approved provider boundary."""
        ...
