from fastapi.testclient import TestClient
import pytest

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
