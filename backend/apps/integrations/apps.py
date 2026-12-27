# apps.py - Configures the integrations Django app for import mappings, rows, and exports.
from django.apps import AppConfig


class IntegrationsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.integrations"
