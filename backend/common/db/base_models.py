# base_models.py - Defines reusable abstract UUID, timestamp, and tenant-scoped base models.
from uuid import uuid4

from django.db import models


class UUIDTimestampModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    version = models.PositiveBigIntegerField(default=1)

    class Meta:
        abstract = True


class TenantScopedModel(UUIDTimestampModel):
    organization = models.ForeignKey(
        "tenancy.Organization",
        on_delete=models.PROTECT,
        related_name="%(app_label)s_%(class)s_set",
    )

    class Meta:
        abstract = True
