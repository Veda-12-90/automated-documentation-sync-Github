"""Append-only audit event boundaries and test doubles."""

from .store import AuditStore, AuditStorePermissionError, InMemoryAuditStore
from .events import AuditEventType, record_audit_event

__all__ = [
    "AuditEventType",
    "AuditStore",
    "AuditStorePermissionError",
    "InMemoryAuditStore",
    "record_audit_event",
]
