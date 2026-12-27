# test_settings.py - Verifies fail-closed production settings and cookie security flags.
import importlib
import sys

import pytest
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


def test_base_security_cookie_defaults() -> None:
    assert settings.SESSION_COOKIE_HTTPONLY is True
    assert settings.X_FRAME_OPTIONS == "DENY"
    assert settings.SECURE_CONTENT_TYPE_NOSNIFF is True
    assert settings.DATABASES["default"]["ENGINE"] == "django.db.backends.postgresql"
    assert settings.DATABASES["default"]["CONN_MAX_AGE"] == 0


def test_production_settings_fail_closed_without_secrets(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in (
        "DJANGO_SECRET_KEY",
        "DJANGO_ALLOWED_HOSTS",
        "DJANGO_CSRF_TRUSTED_ORIGINS",
        "DB_NAME",
        "DB_USER",
        "DB_PASSWORD",
        "DB_HOST",
    ):
        monkeypatch.delenv(var, raising=False)
    sys.modules.pop("config.settings.production", None)
    with pytest.raises(ImproperlyConfigured):
        importlib.import_module("config.settings.production")
    sys.modules.pop("config.settings.production", None)


def test_production_settings_enforce_tls_cookies_when_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DJANGO_SECRET_KEY", "test-prod-secret-value-not-real")
    monkeypatch.setenv("DJANGO_ALLOWED_HOSTS", "erp.example.invalid")
    monkeypatch.setenv("DJANGO_CSRF_TRUSTED_ORIGINS", "https://erp.example.invalid")
    monkeypatch.setenv("DB_NAME", "arvo_prod_example")
    monkeypatch.setenv("DB_USER", "arvo_runtime")
    monkeypatch.setenv("DB_PASSWORD", "not-a-real-password")
    monkeypatch.setenv("DB_HOST", "db.internal")
    sys.modules.pop("config.settings.production", None)
    mod = importlib.import_module("config.settings.production")
    try:
        assert mod.DEBUG is False
        assert mod.SESSION_COOKIE_HTTPONLY is True
        assert mod.SESSION_COOKIE_SECURE is True
        assert mod.CSRF_COOKIE_SECURE is True
        assert mod.SECURE_SSL_REDIRECT is True
        assert mod.DATABASES["default"]["CONN_MAX_AGE"] == 0
    finally:
        sys.modules.pop("config.settings.production", None)
