# base_models.py - Defines reusable abstract UUID and versioned timestamp models.
from uuid import uuid4

from django.db import models


class UUIDTimestampModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    version = models.BigIntegerField(default=1)

    class Meta:
        abstract = True
