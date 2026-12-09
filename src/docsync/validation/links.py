"""Link-check validator boundary."""

from dataclasses import dataclass

from .models import ValidationResult, ValidationStatus


@dataclass(frozen=True)
class LinkCheckValidator:
    """Link validation boundary; no network access is performed here."""

    behavior: str = "pass"

    def validate(self, content: str) -> ValidationResult:
        del content
        if self.behavior == "fail":
            return ValidationResult(
                validator_name="links",
                status=ValidationStatus.FAILED,
                message="One or more documentation links are invalid.",
            )
        if self.behavior == "unavailable":
            return ValidationResult(
                validator_name="links",
                status=ValidationStatus.SKIPPED,
                message="Link checking is unavailable.",
            )
        return ValidationResult(
            validator_name="links",
            status=ValidationStatus.PASSED,
            message="Link validation passed.",
        )
