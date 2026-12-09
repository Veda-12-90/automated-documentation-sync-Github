import hashlib
import hmac
import json

import pytest
from pydantic import SecretStr

from docsync.webhooks import (
    InMemoryDuplicateDeliveryStore,
    InvalidWebhookPayload,
    InvalidWebhookSignature,
    parse_push_payload,
    process_push_webhook,
    verify_github_signature,
)


SECRET = SecretStr("test-webhook-secret")


def push_payload_bytes(*, repository="owner/repository", ref="refs/heads/main"):
    return json.dumps(
        {
            "repository": {"full_name": repository},
            "ref": ref,
            "before": "1111111111111111111111111111111111111111",
            "after": "2222222222222222222222222222222222222222",
            "sender": {"login": "developer"},
        }
    ).encode("utf-8")


def signed_header(payload: bytes) -> str:
    digest = hmac.new(
        SECRET.get_secret_value().encode("utf-8"),
        payload,
        hashlib.sha256,
    ).hexdigest()
    return f"sha256={digest}"


def test_valid_signature_and_push_payload_are_accepted():
    payload = push_payload_bytes()

    assert verify_github_signature(payload, signed_header(payload), SECRET)
    parsed = parse_push_payload(payload, "push")

    assert parsed.repository_full_name == "owner/repository"
    assert parsed.ref == "refs/heads/main"
    assert parsed.before_sha == "1111111111111111111111111111111111111111"
    assert parsed.after_sha == "2222222222222222222222222222222222222222"


def test_invalid_signature_is_rejected():
    payload = push_payload_bytes()

    assert not verify_github_signature(payload, "sha256=wrong", SECRET)
    with pytest.raises(InvalidWebhookSignature):
        process_push_webhook(
            payload=payload,
            event_type="push",
            delivery_id="delivery-1",
            signature_header="sha256=wrong",
            secret=SECRET,
            deliveries=InMemoryDuplicateDeliveryStore(),
        )


def test_duplicate_delivery_is_processed_only_once():
    payload = push_payload_bytes()
    deliveries = InMemoryDuplicateDeliveryStore()

    first = process_push_webhook(
        payload=payload,
        event_type="push",
        delivery_id="delivery-1",
        signature_header=signed_header(payload),
        secret=SECRET,
        deliveries=deliveries,
    )
    duplicate = process_push_webhook(
        payload=payload,
        event_type="push",
        delivery_id="delivery-1",
        signature_header=signed_header(payload),
        secret=SECRET,
        deliveries=deliveries,
    )

    assert first is not None
    assert duplicate is None


@pytest.mark.parametrize(
    "payload,event_type",
    [
        (b"{not-json", "push"),
        (b"[]", "push"),
        (json.dumps({"repository": {"full_name": "owner/repository"}}).encode(), "push"),
        (push_payload_bytes(), "issues"),
        (b"{}", "push"),
    ],
)
def test_malformed_or_wrong_event_payload_is_rejected(payload, event_type):
    with pytest.raises(InvalidWebhookPayload):
        parse_push_payload(payload, event_type)


def test_missing_delivery_id_is_rejected():
    payload = push_payload_bytes()

    with pytest.raises(InvalidWebhookPayload):
        process_push_webhook(
            payload=payload,
            event_type="push",
            delivery_id=None,
            signature_header=signed_header(payload),
            secret=SECRET,
            deliveries=InMemoryDuplicateDeliveryStore(),
        )
