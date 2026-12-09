"""Append-only audit persistence interface."""

from datetime import datetime, UTC
from typing import Protocol
from uuid import uuid4

from docsync.contracts.audit import AuditEvent


class AuditStorePermissionError(RuntimeError):
    """Raised if normal application code attempts mutation/deletion."""


class AuditStore(Protocol):
    def append(self, event: AuditEvent) -> AuditEvent:
        """Append an event; update and delete operations are not part of the interface."""
        ...

    def list_events(self) -> tuple[AuditEvent, ...]:
        """Read audit history."""
        ...


class InMemoryAuditStore:
    """Test-only append-only store with no update or delete methods."""

    def __init__(self) -> None:
        self._events: dict[str, AuditEvent] = {}

    def append(self, event: AuditEvent) -> AuditEvent:
        if event.event_id in self._events:
            raise AuditStorePermissionError("Audit event IDs cannot be appended twice.")
        self._events[event.event_id] = event
        return event

    def list_events(self) -> tuple[AuditEvent, ...]:
        return tuple(
            self._events[event_id]
            for event_id in sorted(self._events, key=lambda key: self._events[key].occurred_at)
        )

    def make_event(
        self,
        event_type: str,
        subject_id: str | None = None,
        details: dict | None = None,
    ) -> AuditEvent:
        return AuditEvent(
            event_id=str(uuid4()),
            event_type=event_type,
            occurred_at=datetime.now(UTC),
            subject_id=subject_id,
            details=details or {},
        )
