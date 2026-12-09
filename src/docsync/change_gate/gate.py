"""Documentation-only source-change gate."""

from docsync.github.models import ChangedFile

from .classification import (
    ArtifactKind,
    ArtifactStatus,
    ChangeGateResult,
)
from .registry import ConfigurableArtifactRegistry


def evaluate_change_gate(
    changed_files: list[ChangedFile],
    registry: ConfigurableArtifactRegistry,
) -> ChangeGateResult:
    """Determine whether an analysis job is required."""

    artifacts = tuple(
        registry.classify(changed_file.path)
        for changed_file in changed_files
    )

    classified_source = any(
        artifact.status == ArtifactStatus.CLASSIFIED
        and artifact.kind == ArtifactKind.SOURCE
        for artifact in artifacts
    )
    classified_documentation = any(
        artifact.status == ArtifactStatus.CLASSIFIED
        and artifact.kind == ArtifactKind.DOCUMENTATION
        for artifact in artifacts
    )

    # Mixed source/documentation and source-only changes are eligible.
    should_enqueue = classified_source

    skipped = tuple(
        artifact
        for artifact in artifacts
        if artifact.status in (ArtifactStatus.UNSUPPORTED, ArtifactStatus.AMBIGUOUS)
    )

    # Documentation-only recognized artifacts are also skipped.
    if classified_documentation and not classified_source:
        skipped = (*skipped, *(
            artifact
            for artifact in artifacts
            if artifact.status == ArtifactStatus.CLASSIFIED
            and artifact.kind == ArtifactKind.DOCUMENTATION
        ))

    return ChangeGateResult(
        should_enqueue_analysis=should_enqueue,
        artifacts=artifacts,
        skipped_artifacts=skipped,
    )
