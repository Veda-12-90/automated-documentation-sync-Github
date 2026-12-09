from fastapi.testclient import TestClient
import pytest
import hashlib
import hmac
import json
from pydantic import SecretStr

from docsync.api.app import create_app
from docsync.config.settings import (
    ApplicationSettings,
    MissingRequiredSettingsError,
)


def test_health_returns_success():
    client = TestClient(create_app(settings=ApplicationSettings()))

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_version_returns_application_version():
    client = TestClient(create_app(settings=ApplicationSettings()))

    response = client.get("/version")

    assert response.status_code == 200
    assert response.json() == {"version": "0.1.0"}


def test_ready_returns_success_without_sensitive_configuration():
    client = TestClient(
        create_app(
            settings=ApplicationSettings(
                environment="test",
                log_level="INFO",
            )
        )
    )

    response = client.get("/ready")
    payload = response.json()

    assert response.status_code == 200
    assert payload == {"status": "ready", "environment": "test"}
    assert "log_level" not in payload
    assert "secret" not in response.text.lower()


def test_missing_required_setting_fails_during_app_creation(monkeypatch):
    monkeypatch.delenv("DOCSYNC_TEST_REQUIRED", raising=False)

    with pytest.raises(MissingRequiredSettingsError) as exc_info:
        create_app(required_environment_names=("DOCSYNC_TEST_REQUIRED",))

    assert exc_info.value.missing_names == ("DOCSYNC_TEST_REQUIRED",)


def test_invalid_application_settings_fail_during_app_creation(monkeypatch):
    monkeypatch.setenv("DOCSYNC_LOG_LEVEL", "VERBOSE")

    with pytest.raises(ValueError):
        create_app()


def test_unknown_route_uses_structured_error_response():
    client = TestClient(create_app(settings=ApplicationSettings()))

    response = client.get("/does-not-exist")

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "not_found",
            "message": "Not Found",
            "details": {},
        }
    }


def local_secret_app():
    return create_app(
        settings=ApplicationSettings(
            environment="test",
            github_webhook_secret=SecretStr("test-local-webhook-secret"),
        )
    )


def signed_push_payload(payload):
    secret = "test-local-webhook-secret"
    digest = hmac.new(
        secret.encode("utf-8"),
        payload,
        hashlib.sha256,
    ).hexdigest()
    return f"sha256={digest}"


def test_local_webhook_creates_mock_proposal():
    client = TestClient(local_secret_app())
    payload = json.dumps(
        {
            "repository": {"full_name": "owner/repository"},
            "ref": "refs/heads/main",
            "before": "1111111111111111111111111111111111111111",
            "after": "2222222222222222222222222222222222222222",
            "changed_files": [
                {"path": "src/app.py", "status": "modified"},
            ],
        }
    ).encode("utf-8")

    response = client.post(
        "/webhooks/github",
        content=payload,
        headers={
            "X-GitHub-Event": "push",
            "X-GitHub-Delivery": "delivery-1",
            "X-Hub-Signature-256": signed_push_payload(payload),
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "proposal_created"
    assert body["proposal_id"]


def test_local_webhook_duplicate_delivery_is_idempotent():
    client = TestClient(local_secret_app())
    payload = json.dumps(
        {
            "repository": {"full_name": "owner/repository"},
            "ref": "refs/heads/main",
            "before": "1" * 40,
            "after": "2" * 40,
            "changed_files": [{"path": "src/app.py", "status": "modified"}],
        }
    ).encode("utf-8")
    headers = {
        "X-GitHub-Event": "push",
        "X-GitHub-Delivery": "duplicate-delivery",
        "X-Hub-Signature-256": signed_push_payload(payload),
    }

    first = client.post("/webhooks/github", content=payload, headers=headers)
    duplicate = client.post("/webhooks/github", content=payload, headers=headers)

    assert first.status_code == 200
    assert duplicate.status_code == 200
    assert duplicate.json()["status"] == "duplicate"


def test_documentation_only_webhook_is_skipped():
    client = TestClient(local_secret_app())
    payload = json.dumps(
        {
            "repository": {"full_name": "owner/repository"},
            "ref": "refs/heads/main",
            "before": "1" * 40,
            "after": "2" * 40,
            "changed_files": [{"path": "README.md", "status": "modified"}],
        }
    ).encode("utf-8")

    response = client.post(
        "/webhooks/github",
        content=payload,
        headers={
            "X-GitHub-Event": "push",
            "X-GitHub-Delivery": "docs-only",
            "X-Hub-Signature-256": signed_push_payload(payload),
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "skipped"


def test_local_approval_publish_and_audit_workflow():
    client = TestClient(local_secret_app())
    payload = json.dumps(
        {
            "repository": {"full_name": "owner/repository"},
            "ref": "refs/heads/main",
            "before": "1" * 40,
            "after": "2" * 40,
            "changed_files": [{"path": "src/app.py", "status": "modified"}],
        }
    ).encode("utf-8")
    webhook = client.post(
        "/webhooks/github",
        content=payload,
        headers={
            "X-GitHub-Event": "push",
            "X-GitHub-Delivery": "workflow-delivery",
            "X-Hub-Signature-256": signed_push_payload(payload),
        },
    )
    proposal_id = webhook.json()["proposal_id"]

    approve = client.post(
        f"/proposals/{proposal_id}/approve",
        json={
            "reviewer_identity": "maintainer",
            "current_commit_sha": "2" * 40,
        },
    )
    assert approve.status_code == 200

    publish = client.post(
        f"/proposals/{proposal_id}/publish",
        json={
            "branch_name": "docs/demo",
            "triggering_ref": "refs/heads/main",
            "current_commit_sha": "2" * 40,
        },
    )
    assert publish.status_code == 200

    audit = client.get("/audit")
    assert audit.status_code == 200
    event_types = {event["event_type"] for event in audit.json()["events"]}
    assert "documentation.proposal.approved" in event_types
    assert "documentation.publishing.applied" in event_types
