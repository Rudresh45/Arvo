# models.py - Defines security events, notifications, preferences, platform audit, and reconciliation runs.
from typing import ClassVar
from uuid import uuid4

from django.conf import settings
from django.db import models
from django.utils import timezone

from common.db.base_models import TenantScopedModel, UUIDTimestampModel


class SecurityEvent(TenantScopedModel):
    actor_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="security_events",
    )
    event_type = models.CharField(max_length=60)
    occurred_at = models.DateTimeField(default=timezone.now)
    risk_level = models.CharField(max_length=16, default="INFO")
    correlation_id = models.UUIDField(default=uuid4)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "security_events"


class Notification(TenantScopedModel):
    recipient = models.ForeignKey(
        "tenancy.Membership",
        on_delete=models.PROTECT,
        related_name="notifications",
    )
    event = models.ForeignKey(
        "posting.OutboxEvent",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="notifications",
    )
    kind = models.CharField(max_length=40)
    title = models.CharField(max_length=200)
    message = models.TextField()
    action_reference = models.CharField(max_length=240, default="", blank=True)
    read_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=24, default="PENDING")

    class Meta:
        db_table = "notifications"
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["organization", "recipient", "read_at"],
                name="notif_org_recip_read_idx",
            ),
        ]


class NotificationPreference(TenantScopedModel):
    membership = models.ForeignKey(
        "tenancy.Membership",
        on_delete=models.PROTECT,
        related_name="notification_preferences",
    )
    event_kind = models.CharField(max_length=60)
    channel = models.CharField(max_length=24)
    enabled = models.BooleanField(default=True)

    class Meta:
        db_table = "notification_preferences"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["organization", "membership", "event_kind", "channel"],
                name="notif_pref_uniq",
            ),
        ]


class PlatformAuditEvent(UUIDTimestampModel):
    actor_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="platform_audit_events",
    )
    target_organization = models.ForeignKey(
        "tenancy.Organization",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="platform_audit_events",
    )
    action = models.CharField(max_length=100)
    occurred_at = models.DateTimeField(default=timezone.now)
    reason = models.TextField(default="", blank=True)
    correlation_id = models.UUIDField(default=uuid4)
    sanitized_metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "platform_audit_events"


class ReconciliationRun(TenantScopedModel):
    run_kind = models.CharField(max_length=40)
    as_of_date = models.DateField()
    status = models.CharField(max_length=24, default="RUNNING")
    started_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(null=True, blank=True)
    discrepancy_count = models.PositiveIntegerField(default=0)
    summary = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "reconciliation_runs"
