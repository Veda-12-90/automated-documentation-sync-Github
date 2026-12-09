from docsync.change_gate import ArtifactKind, ConfigurableArtifactRegistry, evaluate_change_gate
from docsync.github.models import ChangedFile
from docsync.jobs import deterministic_analysis_job_id


def test_multiple_branch_jobs_have_distinct_deterministic_ids():
    main_job = deterministic_analysis_job_id(
        "owner/repository",
        "refs/heads/main",
        "1" * 40,
    )
    feature_job = deterministic_analysis_job_id(
        "owner/repository",
        "refs/heads/feature",
        "1" * 40,
    )

    assert main_job != feature_job


def test_mixed_branch_change_is_analyzed_on_feature_branch():
    registry = ConfigurableArtifactRegistry()
    registry.register(
        lambda path: ArtifactKind.SOURCE if path.endswith(".py") else (
            ArtifactKind.DOCUMENTATION if path.endswith(".md") else None
        )
    )
    gate = evaluate_change_gate(
        [
            ChangedFile(
                repository_full_name="owner/repository",
                ref="refs/heads/feature",
                path="src/app.py",
                status="modified",
            ),
            ChangedFile(
                repository_full_name="owner/repository",
                ref="refs/heads/feature",
                path="README.md",
                status="modified",
            ),
        ],
        registry,
    )

    assert gate.should_enqueue_analysis
