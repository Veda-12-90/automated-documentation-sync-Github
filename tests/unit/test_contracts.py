from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from docsync.contracts import (
    AnalysisJob,
    AuditEvent,
    DocumentationProposal,
    GitHubWebhookEvent,
)


NOW = datetime(2026, 12, 9, 16, 0, tzinfo=UTC)


def test_github_webhook_event_serialization_round_trip():
    event = GitHubWebhookEvent(
        delivery_id="delivery-1",
        repository_full_name="owner/repository",
        ref="refs/heads/main",
        commit_sha="abc123",
        occurred_at=NOW,
    )

    serialized = event.model_dump(mode="json")
    restored = GitHubWebhookEvent.model_validate(serialized)

    assert restored == event


def test_analysis_job_serialization_round_trip():
    job = AnalysisJob(
        job_id="job-1",
        repository_full_name="owner/repository",
        ref="refs/heads/feature",
        commit_sha="def456",
        requested_at=NOW,
    )

    assert AnalysisJob.model_validate(job.model_dump(mode="json")) == job


def test_documentation_proposal_serialization_round_trip():
    proposal = DocumentationProposal(
        proposal_id="proposal-1",
        repository_full_name="owner/repository",
        source_commit_sha="def456",
        patch="--- a/README.md\n+++ b/README.md\n",
        rationale="Update project usage documentation.",
        affected_files=("README.md",),
        created_at=NOW,
    )

    assert DocumentationProposal.model_validate(proposal.model_dump(mode="json")) == proposal


def test_audit_event_serialization_round_trip():
    event = AuditEvent(
        event_id="audit-1",
        event_type="source.change.analyzed",
        occurred_at=NOW,
        subject_id="job-1",
        details={"branch": "main"},
    )

    assert AuditEvent.model_validate(event.model_dump(mode="json")) == event


@pytest.mark.parametrize(
    "model, payload",
    [
        (
            GitHubWebhookEvent,
            {
                "delivery_id": "",
                "repository_full_name": "owner/repository",
                "ref": "refs/heads/main",
                "commit_sha": "abc123",
                "occurred_at": NOW,
            },
        ),
        (
            AnalysisJob,
            {
                "job_id": "job-1",
                "repository_full_name": "owner/repository",
                "ref": "refs/heads/main",
                "commit_sha": "",
                "requested_at": NOW,
            },
        ),
        (
            DocumentationProposal,
            {
                "proposal_id": "proposal-1",
                "repository_full_name": "owner/repository",
                "source_commit_sha": "abc123",
                "patch": "",
                "created_at": NOW,
            },
        ),
        (
            AuditEvent,
            {
                "event_id": "",
                "event_type": "source.change.analyzed",
                "occurred_at": NOW,
            },
        ),
    ],
)
def test_contracts_reject_invalid_required_fields(model, payload):
    with pytest.raises(ValidationError):
        model.model_validate(payload)


def test_contracts_reject_unrecognized_fields():
    with pytest.raises(ValidationError):
        GitHubWebhookEvent(
            delivery_id="delivery-1",
            repository_full_name="owner/repository",
            ref="refs/heads/main",
            commit_sha="abc123",
            occurred_at=NOW,
            unrecognized=True,
        )
