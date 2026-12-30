# base.py - Defines shared Django, DRF, session, and OpenAPI settings.
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def env_list(name: str, default: str = "") -> list[str]:
    raw = os.environ.get(name, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


def postgres_db_from_env(default_name: str = "arvo_dev") -> dict[str, object]:
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("DB_NAME", default_name),
        "USER": os.environ.get("DB_USER", ""),
        "PASSWORD": os.environ.get("DB_PASSWORD", ""),
        "HOST": os.environ.get("DB_HOST", "127.0.0.1"),
        "PORT": os.environ.get("DB_PORT", "").strip() or "5432",
        "CONN_MAX_AGE": 0,
        "OPTIONS": {"connect_timeout": 5},
    }


INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "rest_framework",
    "drf_spectacular",
    "apps.identity",
    "apps.tenancy",
    "apps.access",
    "apps.configuration",
    "apps.masters",
    "apps.inventory",
    "apps.finance",
    "apps.posting",
    "apps.operations",
    "apps.sales",
    "apps.procurement",
    "apps.taxation",
    "apps.documents",
    "apps.workflow",
    "apps.integrations",
]

MIDDLEWARE = [
    "common.security.middleware.RequestIDMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = []

AUTH_USER_MODEL = "identity.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = False
USE_TZ = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_FAILURE_VIEW = "common.api.errors.csrf_failure_view"
SESSION_ENGINE = "django.contrib.sessions.backends.db"

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "django_cache",
    }
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "structured": {
            "format": "ts=%(asctime)s level=%(levelname)s logger=%(name)s msg=%(message)s",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "structured",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        "django.request": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
        "django.security": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
    },
}

SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "common.security.authentication.CsrfEnforcingSessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",
    ],
    "DEFAULT_SCHEMA_CLASS": "common.api.schema.ArvoAutoSchema",
    "EXCEPTION_HANDLER": "common.api.exception_handler.arvo_exception_handler",
    "DEFAULT_THROTTLE_RATES": {
        "login": "20/min",
    },
    "NUM_PROXIES": int(os.environ.get("DRF_NUM_PROXIES", "1")),
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Arvo ERP API",
    "DESCRIPTION": "V1 backend API contract (draft; live PostgreSQL integration verification pending).",
    "VERSION": "0.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SCHEMA_PATH_PREFIX": r"/api/v1",
    "ENUM_NAME_OVERRIDES": {
        "MembershipStatusEnum": "apps.tenancy.models.MembershipStatus.choices",
        "InvitationStatusEnum": "apps.tenancy.models.InvitationStatus.choices",
        "ConfigVersionStatusEnum": "apps.configuration.models.ConfigVersionStatus.choices",
        "TemplateStatusEnum": "apps.configuration.models.TemplateStatus.choices",
        "ImportBatchStatusEnum": "apps.masters.models.ImportBatchStatus.choices",
        "StockCountStatusEnum": "apps.inventory.models.StockCountStatus.choices",
        "StockTransferStatusEnum": "apps.inventory.models.StockTransferStatus.choices",
        "StockAdjustmentStatusEnum": "apps.inventory.models.StockAdjustmentStatus.choices",
        "JournalStatusEnum": "apps.finance.models.JournalStatus.choices",
        "FiscalPeriodStatusEnum": "apps.finance.models.FiscalPeriodStatus.choices",
        "InvoiceStatusEnum": "apps.finance.models.InvoiceStatus.choices",
        "OpenItemStatusEnum": "apps.finance.models.OpenItemStatus.choices",
        "IdempotencyStateEnum": "apps.posting.models.IdempotencyState.choices",
        "OutboxStatusEnum": "apps.posting.models.OutboxStatus.choices",
        "DurableJobStatusEnum": "apps.posting.models.DurableJobStatus.choices",
        "ExternalTaxStatusEnum": "apps.taxation.models.ExternalTaxStatus.choices",
    },
}
