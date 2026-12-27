# api.py - Exposes procurement headers, line items, goods receipts, returns, and PO approval.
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
from apps.procurement.models import (
    GoodsReceipt,
    GoodsReceiptItem,
    PurchaseOrder,
    PurchaseOrderItem,
    PurchaseRequisition,
    PurchaseRequisitionItem,
    PurchaseReturn,
    PurchaseReturnItem,
)
from common.api.errors import ConflictError, NotFoundError, PermissionDeniedError
from common.api.tenant_views import (
    TenantContext,
    TenantDetailView,
    TenantListCreateView,
    _assert_scoped_permission,
    tenant_request_scope,
)


class PurchaseRequisitionSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseRequisition
        fields = ("id", "branch", "warehouse", "requested_by", "number", "document_date", "status", "need_by", "reason", "version")
        read_only_fields = ("id", "requested_by", "status", "version")


class PurchaseRequisitionItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseRequisitionItem
        fields = ("id", "requisition", "line_no", "variant", "uom", "quantity", "base_qty", "uom_factor", "approved_base_qty")
        read_only_fields = ("id", "approved_base_qty")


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


class PurchaseOrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseOrderItem
        fields = ("id", "purchase_order", "requisition_item", "destination_warehouse", "line_no", "variant", "description", "uom", "quantity", "uom_factor", "base_qty", "unit_price", "discount_amount", "taxable_amount", "tax_amount", "line_total", "cancelled_base_qty")
        read_only_fields = ("id", "cancelled_base_qty")


class GoodsReceiptSerializer(serializers.ModelSerializer):
    class Meta:
        model = GoodsReceipt
        fields = ("id", "branch", "number", "document_date", "status", "currency", "configuration", "purchase_order", "warehouse", "version")
        read_only_fields = ("id", "status", "version")


class GoodsReceiptItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = GoodsReceiptItem
        fields = ("id", "goods_receipt", "purchase_order_item", "variant", "line_no", "accepted_base_qty", "rejected_base_qty", "recognized_unit_cost")
        read_only_fields = ("id",)


class PurchaseReturnSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseReturn
        fields = ("id", "branch", "number", "document_date", "status", "currency", "configuration", "supplier", "goods_receipt", "warehouse", "reason", "version")
        read_only_fields = ("id", "status", "version")


class PurchaseReturnItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseReturnItem
        fields = ("id", "purchase_return", "goods_receipt_item", "variant", "line_no", "base_qty", "unit_cost")
        read_only_fields = ("id", "unit_cost")


class PurchaseRequisitionListCreateView(TenantListCreateView):
    model = PurchaseRequisition
    serializer_class = PurchaseRequisitionSerializer
    read_permission = "procurement.requisition.read"
    write_permission = "procurement.requisition.manage"
    scope_branch_field = "branch"
    scope_warehouse_field = "warehouse"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(
            organization_id=ctx.organization_id,
            created_by_id=ctx.membership_id,
            requested_by_id=ctx.membership_id,
        )


class PurchaseRequisitionItemListCreateView(TenantListCreateView):
    model = PurchaseRequisitionItem
    serializer_class = PurchaseRequisitionItemSerializer
    read_permission = "procurement.requisition.read"
    write_permission = "procurement.requisition.manage"
    ordering = ("requisition_id", "line_no", "id")


class PurchaseOrderListCreateView(TenantListCreateView):
    model = PurchaseOrder
    serializer_class = PurchaseOrderSerializer
    read_permission = "procurement.order.read"
    write_permission = "procurement.order.manage"
    scope_branch_field = "branch"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class PurchaseOrderDetailView(TenantDetailView):
    model = PurchaseOrder
    serializer_class = PurchaseOrderSerializer
    read_permission = "procurement.order.read"
    write_permission = "procurement.order.manage"
    scope_branch_field = "branch"


class PurchaseOrderItemListCreateView(TenantListCreateView):
    model = PurchaseOrderItem
    serializer_class = PurchaseOrderItemSerializer
    read_permission = "procurement.order.read"
    write_permission = "procurement.order.manage"
    ordering = ("purchase_order_id", "line_no", "id")


@method_decorator(csrf_protect, name="dispatch")
class ApprovePurchaseOrderView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request: Request, pk: UUID) -> Response:
        with tenant_request_scope(request, permission_code="procurement.order.approve", allow_location_scoped=True) as ctx:
            po = (
                PurchaseOrder.objects.select_for_update()
                .filter(organization_id=ctx.organization_id, pk=pk)
                .first()
            )
            if po is None:
                raise NotFoundError()
            _assert_scoped_permission(ctx, "procurement.order.approve", branch_id=po.branch_id)
            if po.status != "DRAFT":
                raise ConflictError(f"Only DRAFT purchase orders can be approved (got {po.status}).")
            if po.created_by_id == ctx.membership_id:
                raise PermissionDeniedError(
                    "Creator cannot approve their own purchase order.",
                    error_code="separation_of_duties_violation",
                )
            if not PurchaseOrderItem.objects.filter(organization_id=ctx.organization_id, purchase_order_id=po.id).exists():
                raise ConflictError("Purchase order requires at least one line item before approval.")
            po.status = "APPROVED"
            po.approved_by_id = ctx.membership_id
            po.approved_at = timezone.now()
            po.version += 1
            po.save(update_fields=["status", "approved_by_id", "approved_at", "version", "updated_at"])
            record_audit_event(
                organization_id=ctx.organization_id,
                actor_user_id=ctx.user_id,
                actor_membership_id=ctx.membership_id,
                action="purchase_orders.approved",
                target_type="purchase_orders",
                target_id=str(po.pk),
                request_id=ctx.request_id,
            )
            return Response(PurchaseOrderSerializer(po).data, status=status.HTTP_200_OK)


class GoodsReceiptListCreateView(TenantListCreateView):
    model = GoodsReceipt
    serializer_class = GoodsReceiptSerializer
    read_permission = "procurement.receipt.read"
    write_permission = "procurement.receipt.manage"
    scope_branch_field = "branch"
    scope_warehouse_field = "warehouse"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class GoodsReceiptItemListCreateView(TenantListCreateView):
    model = GoodsReceiptItem
    serializer_class = GoodsReceiptItemSerializer
    read_permission = "procurement.receipt.read"
    write_permission = "procurement.receipt.manage"
    ordering = ("goods_receipt_id", "line_no", "id")


class PurchaseReturnListCreateView(TenantListCreateView):
    model = PurchaseReturn
    serializer_class = PurchaseReturnSerializer
    read_permission = "procurement.return.read"
    write_permission = "procurement.return.manage"
    scope_branch_field = "branch"
    scope_warehouse_field = "warehouse"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class PurchaseReturnItemListCreateView(TenantListCreateView):
    model = PurchaseReturnItem
    serializer_class = PurchaseReturnItemSerializer
    read_permission = "procurement.return.read"
    write_permission = "procurement.return.manage"
    ordering = ("purchase_return_id", "line_no", "id")
