# api.py - Exposes tenant-scoped security events, notifications, preferences, and reconciliation runs APIs.
from typing import Any
from uuid import UUID

from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, serializers, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.operations.models import (
    Notification,
    NotificationPreference,
    ReconciliationRun,
    SecurityEvent,
)
from common.api.errors import NotFoundError
from common.api.tenant_views import (
    TenantContext,
    TenantListCreateView,
    TenantReadOnlyListView,
    tenant_request_scope,
)


class SecurityEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = SecurityEvent
        fields = ("id", "actor_user", "event_type", "occurred_at", "risk_level", "correlation_id", "metadata")
        read_only_fields = fields


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ("id", "recipient", "event", "kind", "title", "message", "action_reference", "read_at", "status", "created_at")
        read_only_fields = fields


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationPreference
        fields = ("id", "membership", "event_kind", "channel", "enabled")
        read_only_fields = ("id", "membership")


class ReconciliationRunSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReconciliationRun
        fields = ("id", "run_kind", "as_of_date", "status", "discrepancy_count", "summary", "started_at", "completed_at")
        read_only_fields = fields


class SecurityEventListView(TenantReadOnlyListView):
    model = SecurityEvent
    serializer_class = SecurityEventSerializer
    read_permission = "operations.security.read"
    ordering = ("-occurred_at", "id")


class NotificationListView(TenantReadOnlyListView):
    model = Notification
    serializer_class = NotificationSerializer
    read_permission = None

    def get_queryset(self, ctx: TenantContext) -> Any:
        return Notification.objects.filter(
            organization_id=ctx.organization_id,
            recipient_id=ctx.membership_id,
        ).order_by("-created_at", "id")


@method_decorator(csrf_protect, name="dispatch")
class MarkNotificationReadView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @extend_schema(request=None, responses={200: NotificationSerializer})
    def post(self, request: Request, pk: UUID) -> Response:
        with tenant_request_scope(request) as ctx:
            notif = Notification.objects.filter(
                organization_id=ctx.organization_id,
                recipient_id=ctx.membership_id,
                pk=pk,
            ).first()
            if notif is None:
                raise NotFoundError()
            if notif.read_at is None:
                notif.read_at = timezone.now()
                notif.save(update_fields=["read_at", "updated_at"])
            return Response(NotificationSerializer(notif).data, status=status.HTTP_200_OK)


class NotificationPreferenceListCreateView(TenantListCreateView):
    model = NotificationPreference
    serializer_class = NotificationPreferenceSerializer
    read_permission = None
    write_permission = None

    def get_queryset(self, ctx: TenantContext) -> Any:
        return NotificationPreference.objects.filter(
            organization_id=ctx.organization_id,
            membership_id=ctx.membership_id,
        ).order_by("event_kind", "channel")

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, membership_id=ctx.membership_id)


class ReconciliationRunListView(TenantReadOnlyListView):
    model = ReconciliationRun
    serializer_class = ReconciliationRunSerializer
    read_permission = "operations.reconciliation.read"
    ordering = ("-started_at", "id")
