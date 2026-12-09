"""Provider-neutral job queue interfaces with bounded retry configuration."""

from dataclasses import dataclass
from typing import Protocol

from docsync.contracts.jobs import AnalysisJob


class JobEnqueueError(RuntimeError):
    """The job could not be enqueued or failed terminally."""


@dataclass(frozen=True)
class RetryPolicy:
    """Bounded retry policy for a queue implementation."""

    max_attempts: int = 3

    def __post_init__(self) -> None:
        if self.max_attempts < 1:
            raise ValueError("max_attempts must be at least 1.")


class JobEnqueueInterface(Protocol):
    """Asynchronous job enqueue boundary."""

    def enqueue(self, job: AnalysisJob, retry: RetryPolicy) -> str:
        """Enqueue a job and return its deterministic identity."""
        ...


class MockJobQueue:
    """Credential-free in-memory queue implementation."""

    def __init__(self) -> None:
        self.jobs: dict[str, AnalysisJob] = {}
        self.failures: dict[str, Exception] = {}

    def enqueue(self, job: AnalysisJob, retry: RetryPolicy) -> str:
        del retry
        if job.job_id in self.jobs:
            return job.job_id
        self.jobs[job.job_id] = job
        return job.job_id

    def fail_next(self, job_id: str, error: Exception) -> None:
        """Configure a test failure for a queued job."""

        self.failures[job_id] = error

    def execute(self, job_id: str) -> AnalysisJob:
        """Execute a mock queue item and expose terminal failures."""

        error = self.failures.pop(job_id, None)
        if error is not None:
            raise JobEnqueueError(str(error)) from error
        try:
            return self.jobs[job_id]
        except KeyError as exc:
            raise JobEnqueueError("The job is not present in the mock queue.") from exc
