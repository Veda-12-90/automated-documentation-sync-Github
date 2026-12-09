import pytest
from pydantic import SecretStr

from docsync.config.settings import (
    ApplicationSettings,
    MissingRequiredSettingsError,
    load_settings,
    redact_value,
)


def test_application_settings_reads_environment(monkeypatch):
    monkeypatch.setenv("DOCSYNC_ENVIRONMENT", "test")
    monkeypatch.setenv("DOCSYNC_LOG_LEVEL", "DEBUG")

    settings = ApplicationSettings()

    assert settings.environment == "test"
    assert settings.log_level == "DEBUG"


def test_application_settings_rejects_invalid_environment(monkeypatch):
    monkeypatch.setenv("DOCSYNC_ENVIRONMENT", "")

    with pytest.raises(ValueError):
        ApplicationSettings()


def test_application_settings_rejects_invalid_log_level(monkeypatch):
    monkeypatch.setenv("DOCSYNC_LOG_LEVEL", "VERBOSE")

    with pytest.raises(ValueError):
        ApplicationSettings()


def test_load_settings_fails_visibly_for_missing_required_settings(monkeypatch):
    monkeypatch.delenv("DOCSYNC_TEST_REQUIRED", raising=False)

    with pytest.raises(MissingRequiredSettingsError) as exc_info:
        load_settings(required_environment_names=("DOCSYNC_TEST_REQUIRED",))

    assert exc_info.value.missing_names == ("DOCSYNC_TEST_REQUIRED",)
    assert "DOCSYNC_TEST_REQUIRED" in str(exc_info.value)


def test_load_settings_accepts_present_required_setting(monkeypatch):
    monkeypatch.setenv("DOCSYNC_TEST_REQUIRED", "present")

    settings = load_settings(required_environment_names=("DOCSYNC_TEST_REQUIRED",))

    assert settings.environment == "development"


def test_secret_values_are_redacted():
    secret = SecretStr("sensitive-value")

    assert str(secret) == "**********"
    assert secret.get_secret_value() == "sensitive-value"
    assert redact_value(secret) == "[REDACTED]"
