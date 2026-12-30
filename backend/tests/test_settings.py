# test_settings.py - Verifies fail-closed production settings and cookie security flags.
import importlib
import sys

import pytest
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

import config.settings.base as base_settings
from config.settings.base import postgres_db_from_env


def test_base_security_cookie_middleware_and_logging_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    assert base_settings.CACHES["default"]["BACKEND"] == "django.core.cache.backends.db.DatabaseCache"
    assert base_settings.REST_FRAMEWORK["NUM_PROXIES"] >= 1
    assert settings.SESSION_COOKIE_HTTPONLY is True
    assert settings.CSRF_FAILURE_VIEW == "common.api.errors.csrf_failure_view"
    assert settings.X_FRAME_OPTIONS == "DENY"
    assert settings.SECURE_CONTENT_TYPE_NOSNIFF is True
    assert settings.DATABASES["default"]["ENGINE"] == "django.db.backends.postgresql"
    assert settings.DATABASES["default"]["CONN_MAX_AGE"] == 0
    assert settings.MIDDLEWARE[0] == "common.security.middleware.RequestIDMiddleware"
    assert "structured" in settings.LOGGING["formatters"]

    monkeypatch.setenv("DB_PORT", "")
    assert postgres_db_from_env("arvo_dev")["PORT"] == "5432"
    monkeypatch.setenv("DB_PORT", "   ")
    assert postgres_db_from_env("arvo_dev")["PORT"] == "5432"
    assert settings.LOGGING["loggers"]["django"]["handlers"] == ["console"]
    assert settings.LOGGING["loggers"]["django.request"]["propagate"] is False
    assert settings.LOGGING["loggers"]["django.security"]["propagate"] is False


def test_production_settings_fail_closed_without_or_whitespace_secrets(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    required_vars = (
        "DJANGO_SECRET_KEY",
        "DJANGO_ALLOWED_HOSTS",
        "DJANGO_CSRF_TRUSTED_ORIGINS",
        "DB_NAME",
        "DB_USER",
        "DB_PASSWORD",
        "DB_HOST",
    )
    for var in required_vars:
        monkeypatch.delenv(var, raising=False)
    sys.modules.pop("config.settings.production", None)
    try:
        with pytest.raises(ImproperlyConfigured):
            importlib.import_module("config.settings.production")
    finally:
        sys.modules.pop("config.settings.production", None)

    valid = {
        "DJANGO_SECRET_KEY": "test-prod-secret-value-not-real",
        "DJANGO_ALLOWED_HOSTS": "erp.example.invalid",
        "DJANGO_CSRF_TRUSTED_ORIGINS": "https://erp.example.invalid",
        "DB_NAME": "arvo_prod_example",
        "DB_USER": "arvo_runtime",
        "DB_PASSWORD": "not-a-real-password",
        "DB_HOST": "db.internal",
    }
    for bad_var in required_vars:
        for k, v in valid.items():
            monkeypatch.setenv(k, "   " if k == bad_var else v)
        sys.modules.pop("config.settings.production", None)
        try:
            with pytest.raises(ImproperlyConfigured):
                importlib.import_module("config.settings.production")
        finally:
            sys.modules.pop("config.settings.production", None)


def test_production_settings_enforce_tls_cookies_and_strip_db_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DJANGO_SECRET_KEY", "test-prod-secret-value-not-real")
    monkeypatch.setenv("DJANGO_ALLOWED_HOSTS", "erp.example.invalid")
    monkeypatch.setenv("DJANGO_CSRF_TRUSTED_ORIGINS", "https://erp.example.invalid")
    monkeypatch.setenv("DB_NAME", "  arvo_prod_example  ")
    monkeypatch.setenv("DB_USER", "  arvo_runtime  ")
    monkeypatch.setenv("DB_PASSWORD", "  not-a-real-password  ")
    monkeypatch.setenv("DB_HOST", "  db.internal  ")
    sys.modules.pop("config.settings.production", None)
    mod = importlib.import_module("config.settings.production")
    try:
        assert mod.DEBUG is False
        assert mod.SESSION_COOKIE_HTTPONLY is True
        assert mod.SESSION_COOKIE_SECURE is True
        assert mod.CSRF_COOKIE_SECURE is True
        assert mod.SECURE_SSL_REDIRECT is True
        assert mod.SECURE_HSTS_SECONDS == 31536000
        assert r"^api/v1/health/$" in mod.SECURE_REDIRECT_EXEMPT
        assert r"^api/v1/ready/$" in mod.SECURE_REDIRECT_EXEMPT
        db = mod.DATABASES["default"]
        assert db["NAME"] == "arvo_prod_example"
        assert db["USER"] == "arvo_runtime"
        assert db["PASSWORD"] == "not-a-real-password"
        assert db["HOST"] == "db.internal"
        assert db["CONN_MAX_AGE"] == 0
        assert db["OPTIONS"]["sslmode"] == "require"
        assert db["OPTIONS"]["options"] == "-c lock_timeout=5000 -c statement_timeout=30000"
    finally:
        sys.modules.pop("config.settings.production", None)

    monkeypatch.setenv("DB_SSLMODE", "verify-full")
    sys.modules.pop("config.settings.production", None)
    mod_ssl = importlib.import_module("config.settings.production")
    try:
        assert mod_ssl.DATABASES["default"]["OPTIONS"]["sslmode"] == "verify-full"
    finally:
        sys.modules.pop("config.settings.production", None)
