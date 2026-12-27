# apps.py - Registers the posting coordination and outbox application with Django.
from django.apps import AppConfig


class PostingConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.posting"
    label = "posting"
