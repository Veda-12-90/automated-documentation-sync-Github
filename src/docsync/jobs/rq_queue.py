"""RQ/Redis integration boundary with no production broker configuration."""

from docsync.contracts.jobs import AnalysisJob
from .queue import JobEnqueueError, RetryPolicy


def process_analysis_job(job_payload: dict) -> AnalysisJob:
    """RQ worker entry point that validates the provider-neutral job contract."""

    try:
        return AnalysisJob.model_validate(job_payload)
    except Exception as exc:
        raise JobEnqueueError("The queued analysis job payload is invalid.") from exc


class RQJobQueue:
    """RQ boundary; broker URL and Redis client remain externally configurable."""

    def __init__(self, queue) -> None:
        self._queue = queue

    def enqueue(self, job: AnalysisJob, retry: RetryPolicy) -> str:
        try:
            from rq import Retry

            result = self._queue.enqueue(
                "docsync.jobs.rq_queue.process_analysis_job",
                job.model_dump(mode="json"),
                job_id=job.job_id,
                retry=Retry(max=max(0, retry.max_attempts - 1)),
            )
        except Exception as exc:
            raise JobEnqueueError("The job could not be enqueued.") from exc
        return result.id
