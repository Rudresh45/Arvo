# test.py - Configures PostgreSQL-only test settings without insecure production fallbacks.
import os

from .base import *
from .base import postgres_db_from_env

DEBUG = False
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "test-only-non-production-key")
ALLOWED_HOSTS = ["testserver", "localhost", "127.0.0.1"]

SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
    }
}

DATABASES = {"default": postgres_db_from_env("arvo_test")}
