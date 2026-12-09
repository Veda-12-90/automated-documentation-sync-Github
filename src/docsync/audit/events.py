"""Named audit event types required by the implementation plan."""

from enum import Enum

from docsync.contracts.audit import AuditEvent

from .store import AuditStore


class AuditEventType(str, Enum):
    SOURCE_CHANGE_ANALYZED = "source.change.analyzed"
    PROPOSAL_GENERATED = "documentation.proposal.generated"
    VALIDATION_RESULT = "documentation.validation.result"
    APPROVAL = "documentation.proposal.approved"
    REJECTION = "documentation.proposal.rejected"
    PUBLISHING_APPLIED = "documentation.publishing.applied"
    FAILURE = "documentation.processing.failure"
    SKIPPED = "documentation.processing.skipped"


def record_audit_event(
    store: AuditStore,
    event: AuditEvent,
) -> AuditEvent:
    """Append an event through the normal audit-writer interface."""

    return store.append(event)
