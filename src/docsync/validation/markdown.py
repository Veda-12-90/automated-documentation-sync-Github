"""Markdown validator interface and mock implementation."""

from dataclasses import dataclass

from .models import ValidationResult, ValidationStatus


MarkdownValidationResult = ValidationResult


@dataclass(frozen=True)
class MarkdownValidator:
    """Markdown validation boundary; format is implementation-configurable."""

    behavior: str = "pass"

    def validate(self, content: str) -> ValidationResult:
        del content
        if self.behavior == "fail":
            return ValidationResult(
                validator_name="markdown",
                status=ValidationStatus.FAILED,
                message="Markdown validation failed.",
            )
        if self.behavior == "unavailable":
            return ValidationResult(
                validator_name="markdown",
                status=ValidationStatus.SKIPPED,
                message="Markdown validation is unavailable.",
            )
        return ValidationResult(
            validator_name="markdown",
            status=ValidationStatus.PASSED,
            message="Markdown validation passed.",
        )
