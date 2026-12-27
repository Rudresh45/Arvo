# apps.py - Registers the taxation and GST compliance application with Django.
from django.apps import AppConfig


class TaxationConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.taxation"
    label = "taxation"
