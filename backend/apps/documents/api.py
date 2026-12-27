# api.py - Exposes tenant-scoped private document metadata, versions, and typed record links APIs.
from typing import Any

from rest_framework import serializers

from apps.documents.models import Document, DocumentLink, DocumentVersion
from common.api.tenant_views import TenantContext, TenantDetailView, TenantListCreateView


class DocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = ("id", "title", "category", "uploaded_by", "visibility", "status", "current_version", "retention_until", "created_at")
        read_only_fields = ("id", "uploaded_by", "status", "current_version", "created_at")


class DocumentVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentVersion
        fields = ("id", "document", "version_no", "object_key", "mime_type", "size_bytes", "content_hash", "scan_status", "uploaded_by", "created_at")
        read_only_fields = ("id", "scan_status", "uploaded_by", "created_at")


class DocumentLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentLink
        fields = ("id", "document", "invoice", "supplier_bill", "sales_order", "purchase_order", "delivery", "goods_receipt", "customer", "supplier")
        read_only_fields = ("id",)


class DocumentListCreateView(TenantListCreateView):
    model = Document
    serializer_class = DocumentSerializer
    read_permission = "documents.read"
    write_permission = "documents.manage"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, uploaded_by_id=ctx.membership_id)


class DocumentDetailView(TenantDetailView):
    model = Document
    serializer_class = DocumentSerializer
    read_permission = "documents.read"
    write_permission = "documents.manage"


class DocumentVersionListCreateView(TenantListCreateView):
    model = DocumentVersion
    serializer_class = DocumentVersionSerializer
    read_permission = "documents.read"
    write_permission = "documents.manage"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, uploaded_by_id=ctx.membership_id)


class DocumentLinkListCreateView(TenantListCreateView):
    model = DocumentLink
    serializer_class = DocumentLinkSerializer
    read_permission = "documents.read"
    write_permission = "documents.manage"
