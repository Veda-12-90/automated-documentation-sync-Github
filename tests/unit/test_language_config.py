import pytest
from pydantic import ValidationError

from docsync.languages import (
    ArtifactClassification,
    ArtifactStatus,
    DocumentationMapping,
    MappingConfig,
)


def test_mapping_config_accepts_explicit_override():
    config = MappingConfig(
        mappings=(
            DocumentationMapping(
                source_pattern="src/api/**",
                documentation_path="docs/api.md",
            ),
        )
    )

    assert config.mappings[0].documentation_path == "docs/api.md"


def test_mapping_config_rejects_invalid_mapping():
    with pytest.raises(ValidationError):
        DocumentationMapping(source_pattern="", documentation_path="docs/api.md")


def test_language_artifact_classification_supports_explicit_statuses():
    classified = ArtifactClassification(
        artifact_type="inline_docstring",
        status=ArtifactStatus.CLASSIFIED,
        language="python",
        reason="Configured adapter recognized the artifact.",
    )
    unsupported = ArtifactClassification(
        artifact_type="unknown",
        status=ArtifactStatus.UNSUPPORTED,
        reason="No adapter is configured for this language.",
    )
    ambiguous = ArtifactClassification(
        artifact_type="unknown",
        status=ArtifactStatus.AMBIGUOUS,
        reason="Configured adapters disagree.",
    )

    assert classified.status == ArtifactStatus.CLASSIFIED
    assert unsupported.status == ArtifactStatus.UNSUPPORTED
    assert ambiguous.status == ArtifactStatus.AMBIGUOUS
