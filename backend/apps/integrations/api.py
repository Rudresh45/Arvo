# api.py - Exposes tenant-scoped import mappings, staged import rows, and export jobs APIs.
from typing import Any

from rest_framework import serializers

from apps.integrations.models import ExportJob, ImportMapping, ImportRow
from common.api.tenant_views import (
    TenantContext,
    TenantListCreateView,
    TenantReadOnlyListView,
)


class ImportMappingSerializer(serializers.ModelSerializer):
    class Meta:
        model = ImportMapping
        fields = ("id", "code", "entity_type", "mapping_version", "mapping", "is_active")
        read_only_fields = ("id",)


class ImportRowSerializer(serializers.ModelSerializer):
    class Meta:
        model = ImportRow
        fields = ("id", "batch", "row_no", "normalized_data", "validation_errors", "status", "target_reference")
        read_only_fields = fields


class ExportJobSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExportJob
        fields = ("id", "requested_by", "report_kind", "filters", "status", "result_document", "expires_at", "created_at")
        read_only_fields = ("id", "requested_by", "status", "result_document", "expires_at", "created_at")


class ImportMappingListCreateView(TenantListCreateView):
    model = ImportMapping
    serializer_class = ImportMappingSerializer
    read_permission = "integrations.import.read"
    write_permission = "integrations.import.manage"


class ImportRowListView(TenantReadOnlyListView):
    model = ImportRow
    serializer_class = ImportRowSerializer
    read_permission = "integrations.import.read"
    ordering = ("batch_id", "row_no", "id")


class ExportJobListCreateView(TenantListCreateView):
    model = ExportJob
    serializer_class = ExportJobSerializer
    read_permission = "integrations.export.read"
    write_permission = "integrations.export.request"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, requested_by_id=ctx.membership_id)
