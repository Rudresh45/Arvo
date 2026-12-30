# api.py - Exposes module registry, business templates, versioned configuration, and org settings APIs.
from typing import Any
from uuid import UUID

from django.db.models import F
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from drf_spectacular.utils import extend_schema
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
from apps.configuration.services import (
    assert_config_transition,
    compute_config_checksum,
    validate_custom_field_definition,
)
from apps.tenancy.models import Organization
from common.api.errors import (
    ConflictError,
    ErrorEnvelopeSerializer,
    NotFoundError,
    ValidationAppError,
)
from common.api.schema import paginated_response_serializer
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
        read_only_fields = ("id", "status", "checksum", "activated_at", "activated_by", "version", "created_at")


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

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        entity_code = attrs.get("entity_code", getattr(self.instance, "entity_code", ""))
        field_key = attrs.get("field_key", getattr(self.instance, "field_key", ""))
        field_type = attrs.get("field_type", getattr(self.instance, "field_type", ""))
        try:
            validate_custom_field_definition(entity_code, field_key, field_type)
        except ValueError as exc:
            raise serializers.ValidationError(str(exc)) from exc
        return attrs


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

    @extend_schema(responses={200: paginated_response_serializer(ModuleRegistrySerializer)})
    def get(self, request: Request) -> Response:
        qs = ModuleRegistry.objects.filter(is_active=True).order_by("code")
        return bounded_list_response(request, qs, ModuleRegistrySerializer)


class BusinessTemplateListView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @extend_schema(responses={200: paginated_response_serializer(BusinessTemplateSerializer)})
    def get(self, request: Request) -> Response:
        qs = BusinessTemplate.objects.filter(status="PUBLISHED").order_by("code", "-template_version")
        return bounded_list_response(request, qs, BusinessTemplateSerializer)


class ConfigurationVersionListCreateView(TenantListCreateView):
    model = ConfigurationVersion
    serializer_class = ConfigurationVersionSerializer
    read_permission = "configuration.read"
    write_permission = "configuration.manage"
    ordering = ("-number", "id")

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        config_data = serializer.validated_data.get("config", {})
        if not isinstance(config_data, dict):
            raise ValidationAppError("config must be a JSON object.")
        try:
            checksum = compute_config_checksum(config_data)
        except (TypeError, ValueError) as exc:
            raise ValidationAppError(f"Invalid config JSON: {exc}") from exc
        return serializer.save(organization_id=ctx.organization_id, checksum=checksum)


@method_decorator(csrf_protect, name="dispatch")
class ValidateConfigurationVersionView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @extend_schema(
        request=None,
        responses={200: ConfigurationVersionSerializer, 409: ErrorEnvelopeSerializer},
    )
    def post(self, request: Request, pk: UUID) -> Response:
        with tenant_request_scope(request, permission_code="configuration.manage") as ctx:
            cfg = (
                ConfigurationVersion.objects.select_for_update()
                .filter(organization_id=ctx.organization_id, pk=pk)
                .first()
            )
            if cfg is None:
                raise NotFoundError()
            try:
                assert_config_transition(cfg.status, ConfigVersionStatus.VALIDATED)
            except ValueError as exc:
                raise ConflictError(str(exc), error_code="invalid_configuration_state") from exc
            for cf in CustomFieldDefinition.objects.filter(
                organization_id=ctx.organization_id, configuration_id=cfg.id
            ):
                try:
                    validate_custom_field_definition(cf.entity_code, cf.field_key, cf.field_type)
                except ValueError as exc:
                    raise ValidationAppError(str(exc)) from exc
            try:
                cfg.checksum = compute_config_checksum(cfg.config)
            except (TypeError, ValueError) as exc:
                raise ValidationAppError(f"Invalid config JSON: {exc}") from exc
            cfg.status = ConfigVersionStatus.VALIDATED
            cfg.version += 1
            cfg.save(update_fields=["status", "checksum", "version", "updated_at"])
            record_audit_event(
                organization_id=ctx.organization_id,
                actor_user_id=ctx.user_id,
                actor_membership_id=ctx.membership_id,
                action="configuration_versions.validated",
                target_type="configuration_versions",
                target_id=str(cfg.pk),
                request_id=ctx.request_id,
            )
            return Response(ConfigurationVersionSerializer(cfg).data, status=status.HTTP_200_OK)


@method_decorator(csrf_protect, name="dispatch")
class ActivateConfigurationVersionView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @extend_schema(
        request=None,
        responses={200: ConfigurationVersionSerializer, 409: ErrorEnvelopeSerializer},
    )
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
            try:
                assert_config_transition(cfg.status, ConfigVersionStatus.ACTIVE)
            except ValueError as exc:
                raise ConflictError(str(exc), error_code="invalid_configuration_state") from exc
            ConfigurationVersion.objects.filter(
                organization_id=ctx.organization_id,
                status=ConfigVersionStatus.ACTIVE,
            ).update(status=ConfigVersionStatus.RETIRED, version=F("version") + 1, updated_at=timezone.now())
            cfg.status = ConfigVersionStatus.ACTIVE
            cfg.activated_at = timezone.now()
            cfg.activated_by_id = ctx.membership_id
            cfg.version += 1
            cfg.save(update_fields=["status", "activated_at", "activated_by_id", "version", "updated_at"])
            updated = OrganizationSettings.objects.filter(organization_id=ctx.organization_id).update(
                active_config_id=cfg.id,
                version=F("version") + 1,
                updated_at=timezone.now(),
            )
            if updated == 0:
                OrganizationSettings.objects.create(
                    organization_id=ctx.organization_id,
                    active_config_id=cfg.id,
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
