from datetime import UTC, datetime

import pytest

from docsync.contracts.jobs import AnalysisJob
from docsync.jobs import (
    JobEnqueueError,
    MockJobQueue,
    RetryPolicy,
    deterministic_analysis_job_id,
)
from docsync.jobs.rq_queue import process_analysis_job


def test_analysis_job_id_is_deterministic():
    first = deterministic_analysis_job_id("owner/repository", "refs/heads/main", "abc123")
    second = deterministic_analysis_job_id("owner/repository", "refs/heads/main", "abc123")

    assert first == second
    assert first.startswith("analysis-")


def test_mock_queue_enqueues_and_deduplicates():
    queue = MockJobQueue()
    job = AnalysisJob(
        job_id=deterministic_analysis_job_id(
            "owner/repository",
            "refs/heads/main",
            "abc123",
        ),
        repository_full_name="owner/repository",
        ref="refs/heads/main",
        commit_sha="abc123",
        requested_at=datetime.now(UTC),
    )

    first_id = queue.enqueue(job, RetryPolicy(max_attempts=3))
    second_id = queue.enqueue(job, RetryPolicy(max_attempts=3))

    assert first_id == second_id
    assert queue.execute(first_id) == job


def test_mock_queue_reports_terminal_failure():
    queue = MockJobQueue()
    job = AnalysisJob(
        job_id="analysis-1",
        repository_full_name="owner/repository",
        ref="refs/heads/main",
        commit_sha="abc123",
        requested_at=datetime.now(UTC),
    )
    queue.enqueue(job, RetryPolicy())
    queue.fail_next("analysis-1", RuntimeError("terminal"))

    with pytest.raises(JobEnqueueError, match="terminal"):
        queue.execute("analysis-1")


def test_retry_policy_is_bounded():
    with pytest.raises(ValueError):
        RetryPolicy(max_attempts=0)


def test_rq_worker_entry_validates_job_payload():
    payload = {
        "job_id": "analysis-1",
        "repository_full_name": "owner/repository",
        "ref": "refs/heads/main",
        "commit_sha": "abc123",
        "requested_at": datetime.now(UTC).isoformat(),
    }

    job = process_analysis_job(payload)

    assert job.job_id == "analysis-1"


def test_rq_worker_entry_rejects_invalid_job_payload():
    with pytest.raises(JobEnqueueError):
        process_analysis_job({"job_id": ""})
