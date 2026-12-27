# api.py - Exposes tenant-scoped purchase requisitions, orders, goods receipts, and returns APIs.
from typing import Any

from rest_framework import serializers

from apps.procurement.models import (
    GoodsReceipt,
    PurchaseOrder,
    PurchaseRequisition,
    PurchaseReturn,
)
from common.api.tenant_views import TenantContext, TenantDetailView, TenantListCreateView


class PurchaseRequisitionSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseRequisition
        fields = ("id", "branch", "warehouse", "requested_by", "number", "document_date", "status", "need_by", "reason", "version")
        read_only_fields = ("id", "requested_by", "status", "version")


class PurchaseOrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseOrder
        fields = (
            "id",
            "branch",
            "number",
            "document_date",
            "status",
            "currency",
            "configuration",
            "supplier",
            "grand_total",
            "notes",
            "version",
        )
        read_only_fields = ("id", "status", "grand_total", "version")


class GoodsReceiptSerializer(serializers.ModelSerializer):
    class Meta:
        model = GoodsReceipt
        fields = ("id", "branch", "number", "document_date", "status", "currency", "configuration", "purchase_order", "warehouse", "version")
        read_only_fields = ("id", "status", "version")


class PurchaseReturnSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseReturn
        fields = ("id", "branch", "number", "document_date", "status", "currency", "configuration", "supplier", "goods_receipt", "warehouse", "reason", "version")
        read_only_fields = ("id", "status", "version")


class PurchaseRequisitionListCreateView(TenantListCreateView):
    model = PurchaseRequisition
    serializer_class = PurchaseRequisitionSerializer
    read_permission = "procurement.requisition.read"
    write_permission = "procurement.requisition.manage"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(
            organization_id=ctx.organization_id,
            created_by_id=ctx.membership_id,
            requested_by_id=ctx.membership_id,
        )


class PurchaseOrderListCreateView(TenantListCreateView):
    model = PurchaseOrder
    serializer_class = PurchaseOrderSerializer
    read_permission = "procurement.order.read"
    write_permission = "procurement.order.manage"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class PurchaseOrderDetailView(TenantDetailView):
    model = PurchaseOrder
    serializer_class = PurchaseOrderSerializer
    read_permission = "procurement.order.read"
    write_permission = "procurement.order.manage"


class GoodsReceiptListCreateView(TenantListCreateView):
    model = GoodsReceipt
    serializer_class = GoodsReceiptSerializer
    read_permission = "procurement.receipt.read"
    write_permission = "procurement.receipt.manage"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class PurchaseReturnListCreateView(TenantListCreateView):
    model = PurchaseReturn
    serializer_class = PurchaseReturnSerializer
    read_permission = "procurement.return.read"
    write_permission = "procurement.return.manage"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)
