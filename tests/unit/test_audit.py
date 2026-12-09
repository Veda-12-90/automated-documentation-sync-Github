from docsync.audit import (
    AuditEventType,
    AuditStorePermissionError,
    InMemoryAuditStore,
    record_audit_event,
)


def test_audit_store_appends_required_lifecycle_events():
    store = InMemoryAuditStore()
    event_types = (
        AuditEventType.SOURCE_CHANGE_ANALYZED,
        AuditEventType.PROPOSAL_GENERATED,
        AuditEventType.VALIDATION_RESULT,
        AuditEventType.APPROVAL,
        AuditEventType.REJECTION,
        AuditEventType.PUBLISHING_APPLIED,
        AuditEventType.FAILURE,
        AuditEventType.SKIPPED,
    )

    for event_type in event_types:
        event = store.make_event(event_type.value, details={"test": True})
        record_audit_event(store, event)

    events = store.list_events()

    assert len(events) == len(event_types)
    assert {event.event_type for event in events} == {item.value for item in event_types}


def test_audit_store_duplicate_event_is_rejected():
    store = InMemoryAuditStore()
    event = store.make_event(AuditEventType.VALIDATION_RESULT.value)
    store.append(event)

    try:
        store.append(event)
        assert False, "Duplicate append should be rejected"
    except AuditStorePermissionError:
        pass


def test_normal_audit_store_has_no_update_or_delete_methods():
    store = InMemoryAuditStore()

    assert not hasattr(store, "update")
    assert not hasattr(store, "delete")
