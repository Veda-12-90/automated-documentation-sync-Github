"""Provider-neutral shared data contracts."""

from .events import GitHubWebhookEvent
from .jobs import AnalysisJob
from .proposals import DocumentationProposal
from .audit import AuditEvent

__all__ = [
    "GitHubWebhookEvent",
    "AnalysisJob",
    "DocumentationProposal",
    "AuditEvent",
]
