"""GitHub push webhook verification and payload validation."""

import hashlib
import hmac
import json
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError


class InvalidWebhookSignature(ValueError):
    """The webhook signature is missing or invalid."""


class InvalidWebhookPayload(ValueError):
    """The webhook payload is malformed or missing required identifiers."""


class PushWebhookPayload(BaseModel):
    """Required provider-neutral fields from a GitHub push event."""

    model_config = ConfigDict(extra="allow", frozen=True)

    repository_full_name: str = Field(min_length=1)
    ref: str = Field(min_length=1)
    before_sha: str = Field(min_length=1)
    after_sha: str = Field(min_length=1)
    sender_login: str | None = None


class DuplicateDeliveryStore(Protocol):
    def record_if_new(self, delivery_id: str) -> bool:
        ...


class AcceptedPushWebhook(BaseModel):
    model_config = ConfigDict(frozen=True)

    delivery_id: str = Field(min_length=1)
    payload: PushWebhookPayload


def verify_github_signature(
    payload: bytes,
    signature_header: str | None,
    secret: SecretStr,
) -> bool:
    """Verify an X-Hub-Signature-256 value using constant-time comparison."""

    if not signature_header or not signature_header.startswith("sha256="):
        return False

    supplied_digest = signature_header.removeprefix("sha256=").strip().lower()
    if not supplied_digest:
        return False

    expected_digest = hmac.new(
        secret.get_secret_value().encode("utf-8"),
        payload,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected_digest, supplied_digest)


def parse_push_payload(
    payload: bytes,
    event_type: str | None,
) -> PushWebhookPayload:
    """Validate event type and required payload identifiers."""

    # DR-06 is unresolved: this parser intentionally does not assign force-push,
    # deleted-ref, or truncated-diff policies beyond validating the push fields.
    if event_type != "push":
        raise InvalidWebhookPayload("Only GitHub push events are supported.")

    try:
        document = json.loads(payload)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise InvalidWebhookPayload("The webhook payload is not valid JSON.") from exc

    if not isinstance(document, dict):
        raise InvalidWebhookPayload("The webhook payload must be a JSON object.")

    try:
        repository = document["repository"]
        full_name = repository["full_name"]
        ref = document["ref"]
        before_sha = document["before"]
        after_sha = document["after"]
    except (KeyError, TypeError) as exc:
        raise InvalidWebhookPayload(
            "The push payload is missing a required repository or commit identifier."
        ) from exc

    sender = document.get("sender")
    sender_login = sender.get("login") if isinstance(sender, dict) else None

    try:
        return PushWebhookPayload(
            repository_full_name=full_name,
            ref=ref,
            before_sha=before_sha,
            after_sha=after_sha,
            sender_login=sender_login,
        )
    except ValidationError as exc:
        raise InvalidWebhookPayload("The push payload contains invalid identifiers.") from exc


def process_push_webhook(
    *,
    payload: bytes,
    event_type: str | None,
    delivery_id: str | None,
    signature_header: str | None,
    secret: SecretStr,
    deliveries: DuplicateDeliveryStore,
) -> AcceptedPushWebhook | None:
    """Verify, validate, and deduplicate one push webhook delivery."""

    if not verify_github_signature(payload, signature_header, secret):
        raise InvalidWebhookSignature("The webhook signature is invalid.")
    parsed = parse_push_payload(payload, event_type)
    if not delivery_id:
        raise InvalidWebhookPayload("A GitHub delivery ID is required.")
    if not deliveries.record_if_new(delivery_id):
        return None
    return AcceptedPushWebhook(delivery_id=delivery_id, payload=parsed)
