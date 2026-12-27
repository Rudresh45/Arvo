# api.py - Exposes module registry, business templates, versioned configuration, and org settings APIs.
from typing import Any
from uuid import UUID

from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import permissions, serializers, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.services import record_audit_event
from apps.configuration.models import (
    BusinessTemplate,
    ConfigurationVersion,
    ConfigVersionStatus,
    CustomFieldDefinition,
    ModuleRegistry,
    OrganizationModule,
    OrganizationSettings,
)
from apps.tenancy.models import Organization
from common.api.errors import ConflictError, NotFoundError
from common.api.tenant_views import (
    TenantContext,
    TenantDetailView,
    TenantListCreateView,
    TenantReadOnlyListView,
    bounded_list_response,
    tenant_request_scope,
)


class ModuleRegistrySerializer(serializers.ModelSerializer):
    class Meta:
        model = ModuleRegistry
        fields = ("id", "code", "name", "introduced_version", "capabilities", "is_active")


class BusinessTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessTemplate
        fields = (
            "id",
            "code",
            "template_version",
            "name",
            "industry",
            "config_schema_version",
            "template_data",
            "status",
            "published_at",
        )


class ConfigurationVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConfigurationVersion
        fields = (
            "id",
            "number",
            "template",
            "previous",
            "status",
            "config",
            "checksum",
            "activated_at",
            "activated_by",
            "version",
            "created_at",
        )
        read_only_fields = ("id", "status", "activated_at", "activated_by", "version", "created_at")


class OrganizationModuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrganizationModule
        fields = ("id", "configuration", "module", "enabled", "settings", "version")
        read_only_fields = ("id", "version")


class CustomFieldDefinitionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomFieldDefinition
        fields = (
            "id",
            "configuration",
            "entity_code",
            "field_key",
            "label",
            "field_type",
            "required",
            "validation",
            "display_order",
        )
        read_only_fields = ("id",)


class OrganizationSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrganizationSettings
        fields = (
            "id",
            "timezone",
            "fiscal_year_start_month",
            "default_currency",
            "locale",
            "active_config",
            "default_branch",
            "settings",
            "version",
            "updated_at",
        )
        read_only_fields = ("id", "active_config", "version", "updated_at")


class ModuleRegistryListView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request: Request) -> Response:
        qs = ModuleRegistry.objects.filter(is_active=True).order_by("code")
        return bounded_list_response(request, qs, ModuleRegistrySerializer)


class BusinessTemplateListView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request: Request) -> Response:
        qs = BusinessTemplate.objects.filter(status="PUBLISHED").order_by("code", "-template_version")
        return bounded_list_response(request, qs, BusinessTemplateSerializer)


class ConfigurationVersionListCreateView(TenantListCreateView):
    model = ConfigurationVersion
    serializer_class = ConfigurationVersionSerializer
    read_permission = "configuration.read"
    write_permission = "configuration.manage"
    ordering = ("-number", "id")


@method_decorator(csrf_protect, name="dispatch")
class ActivateConfigurationVersionView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request: Request, pk: UUID) -> Response:
        with tenant_request_scope(request, permission_code="configuration.activate") as ctx:
            Organization.objects.select_for_update().get(pk=ctx.organization_id)
            cfg = (
                ConfigurationVersion.objects.select_for_update()
                .filter(organization_id=ctx.organization_id, pk=pk)
                .first()
            )
            if cfg is None:
                raise NotFoundError()
            if cfg.status not in (ConfigVersionStatus.DRAFT, ConfigVersionStatus.VALIDATED):
                raise ConflictError(f"Cannot activate configuration version in status {cfg.status}.")
            ConfigurationVersion.objects.filter(
                organization_id=ctx.organization_id,
                status=ConfigVersionStatus.ACTIVE,
            ).update(status=ConfigVersionStatus.RETIRED)
            cfg.status = ConfigVersionStatus.ACTIVE
            cfg.activated_at = timezone.now()
            cfg.activated_by_id = ctx.membership_id
            cfg.save(update_fields=["status", "activated_at", "activated_by_id", "updated_at"])
            OrganizationSettings.objects.filter(organization_id=ctx.organization_id).update(
                active_config_id=cfg.id
            )
            record_audit_event(
                organization_id=ctx.organization_id,
                actor_user_id=ctx.user_id,
                actor_membership_id=ctx.membership_id,
                action="configuration_versions.activated",
                target_type="configuration_versions",
                target_id=str(cfg.pk),
                request_id=ctx.request_id,
            )
            return Response(ConfigurationVersionSerializer(cfg).data, status=status.HTTP_200_OK)


class OrganizationModuleListCreateView(TenantListCreateView):
    model = OrganizationModule
    serializer_class = OrganizationModuleSerializer
    read_permission = "configuration.read"
    write_permission = "configuration.manage"


class CustomFieldListCreateView(TenantListCreateView):
    model = CustomFieldDefinition
    serializer_class = CustomFieldDefinitionSerializer
    read_permission = "configuration.read"
    write_permission = "configuration.manage"
    ordering = ("entity_code", "display_order", "field_key")


class OrganizationSettingsListView(TenantReadOnlyListView):
    model = OrganizationSettings
    serializer_class = OrganizationSettingsSerializer
    read_permission = "configuration.read"

    def get_queryset(self, ctx: TenantContext) -> Any:
        return OrganizationSettings.objects.filter(organization_id=ctx.organization_id).order_by("id")


class OrganizationSettingsDetailView(TenantDetailView):
    model = OrganizationSettings
    serializer_class = OrganizationSettingsSerializer
    read_permission = "configuration.read"
    write_permission = "configuration.manage"
