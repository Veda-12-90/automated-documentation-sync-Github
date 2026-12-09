from docsync.change_gate import (
    ArtifactKind,
    ArtifactStatus,
    AmbiguousArtifactAdapter,
    ConfigurableArtifactRegistry,
    evaluate_change_gate,
)
from docsync.github.models import ChangedFile


def source_adapter(path: str) -> ArtifactKind | None:
    if path.endswith(".py"):
        return ArtifactKind.SOURCE
    return None


def documentation_adapter(path: str) -> ArtifactKind | None:
    if path.endswith(".md"):
        return ArtifactKind.DOCUMENTATION
    return None


def registry() -> ConfigurableArtifactRegistry:
    result = ConfigurableArtifactRegistry()
    result.register(source_adapter)
    result.register(documentation_adapter)
    return result


def changed(path: str) -> ChangedFile:
    return ChangedFile(
        repository_full_name="owner/repository",
        ref="refs/heads/main",
        path=path,
        status="modified",
    )


def test_source_only_change_is_enqueued():
    result = evaluate_change_gate([changed("src/app.py")], registry())

    assert result.should_enqueue_analysis
    assert result.artifacts[0].kind == ArtifactKind.SOURCE


def test_documentation_only_change_is_not_enqueued():
    result = evaluate_change_gate([changed("README.md")], registry())

    assert not result.should_enqueue_analysis
    assert result.skipped_artifacts
    assert result.artifacts[0].kind == ArtifactKind.DOCUMENTATION


def test_mixed_source_and_documentation_change_is_enqueued():
    result = evaluate_change_gate(
        [changed("src/app.py"), changed("README.md")],
        registry(),
    )

    assert result.should_enqueue_analysis


def test_unknown_language_is_reported_as_unsupported():
    result = evaluate_change_gate([changed("src/config.unknown")], registry())

    assert not result.should_enqueue_analysis
    assert result.artifacts[0].status == ArtifactStatus.UNSUPPORTED
    assert result.skipped_artifacts


def test_ambiguous_artifact_is_reported_as_skipped():
    def ambiguous(path: str) -> ArtifactKind:
        raise AmbiguousArtifactAdapter(path)

    adapter_registry = ConfigurableArtifactRegistry()
    adapter_registry.register(ambiguous)

    result = evaluate_change_gate([changed("src/unclear")], adapter_registry)

    assert not result.should_enqueue_analysis
    assert result.artifacts[0].status == ArtifactStatus.AMBIGUOUS
    assert result.skipped_artifacts


def test_conflicting_adapters_are_reported_as_ambiguous():
    def conflicting(path: str) -> ArtifactKind:
        del path
        return ArtifactKind.SOURCE

    def conflicting_documentation(path: str) -> ArtifactKind:
        del path
        return ArtifactKind.DOCUMENTATION

    adapter_registry = ConfigurableArtifactRegistry()
    adapter_registry.register(conflicting)
    adapter_registry.register(conflicting_documentation)

    result = evaluate_change_gate([changed("README.md")], adapter_registry)

    assert not result.should_enqueue_analysis
    assert result.artifacts[0].status == ArtifactStatus.AMBIGUOUS
