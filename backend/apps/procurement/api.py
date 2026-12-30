# api.py - Exposes procurement headers, line items, goods receipts, returns, and PO approval.
from decimal import Decimal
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

from apps.access.services import record_audit_event
from apps.masters.services import convert_to_base_qty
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
from common.api.doc_lines import create_financial_doc_line, lock_draft_parent
from common.api.errors import (
    ConflictError,
    ErrorEnvelopeSerializer,
    NotFoundError,
    PermissionDeniedError,
    ValidationAppError,
)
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

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        branch = attrs.get("branch", getattr(self.instance, "branch", None))
        warehouse = attrs.get("warehouse", getattr(self.instance, "warehouse", None))
        if branch is not None and warehouse is not None and warehouse.branch_id != branch.id:
            raise serializers.ValidationError({"warehouse": "Warehouse must belong to the selected branch."})
        return attrs


class PurchaseRequisitionItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseRequisitionItem
        fields = ("id", "requisition", "line_no", "variant", "uom", "quantity", "base_qty", "uom_factor", "approved_base_qty")
        read_only_fields = ("id", "base_qty", "approved_base_qty")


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
        read_only_fields = ("id", "base_qty", "taxable_amount", "tax_amount", "line_total", "cancelled_base_qty")


class GoodsReceiptSerializer(serializers.ModelSerializer):
    class Meta:
        model = GoodsReceipt
        fields = ("id", "branch", "number", "document_date", "status", "currency", "configuration", "purchase_order", "warehouse", "version")
        read_only_fields = ("id", "status", "version")

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        branch = attrs.get("branch", getattr(self.instance, "branch", None))
        warehouse = attrs.get("warehouse", getattr(self.instance, "warehouse", None))
        if branch is not None and warehouse is not None and warehouse.branch_id != branch.id:
            raise serializers.ValidationError({"warehouse": "Warehouse must belong to the selected branch."})
        return attrs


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

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        branch = attrs.get("branch", getattr(self.instance, "branch", None))
        warehouse = attrs.get("warehouse", getattr(self.instance, "warehouse", None))
        if branch is not None and warehouse is not None and warehouse.branch_id != branch.id:
            raise serializers.ValidationError({"warehouse": "Warehouse must belong to the selected branch."})
        return attrs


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
    scope_branch_field = "requisition__branch"
    scope_warehouse_field = "requisition__warehouse"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        data = serializer.validated_data
        lock_draft_parent(
            PurchaseRequisition,
            organization_id=ctx.organization_id,
            parent_id=data["requisition"].id,
            label="purchase requisition",
        )
        try:
            base_qty = convert_to_base_qty(data["quantity"], data["uom_factor"])
        except (TypeError, ValueError) as exc:
            raise ValidationAppError(str(exc)) from exc
        return serializer.save(organization_id=ctx.organization_id, base_qty=base_qty)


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
    editable_statuses = ("DRAFT",)
    scope_branch_field = "branch"


class PurchaseOrderItemListCreateView(TenantListCreateView):
    model = PurchaseOrderItem
    serializer_class = PurchaseOrderItemSerializer
    read_permission = "procurement.order.read"
    write_permission = "procurement.order.manage"
    ordering = ("purchase_order_id", "line_no", "id")
    scope_branch_field = "purchase_order__branch"
    scope_warehouse_field = "destination_warehouse"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return create_financial_doc_line(
            serializer,
            organization_id=ctx.organization_id,
            header_model=PurchaseOrder,
            parent_field="purchase_order",
            label="purchase order",
        )


@method_decorator(csrf_protect, name="dispatch")
class ApprovePurchaseOrderView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @extend_schema(
        request=None,
        responses={200: PurchaseOrderSerializer, 403: ErrorEnvelopeSerializer, 409: ErrorEnvelopeSerializer},
    )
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
        po = (
            PurchaseOrder.objects.select_for_update()
            .filter(
                organization_id=ctx.organization_id,
                pk=serializer.validated_data["purchase_order"].id,
            )
            .first()
        )
        if po is None:
            raise NotFoundError("Purchase order not found.")
        if po.status not in ("APPROVED", "PARTIAL"):
            raise ConflictError(
                f"Goods receipt requires APPROVED or PARTIAL purchase order (got {po.status}).",
                error_code="invalid_document_state",
            )
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class GoodsReceiptItemListCreateView(TenantListCreateView):
    model = GoodsReceiptItem
    serializer_class = GoodsReceiptItemSerializer
    read_permission = "procurement.receipt.read"
    write_permission = "procurement.receipt.manage"
    ordering = ("goods_receipt_id", "line_no", "id")
    scope_branch_field = "goods_receipt__branch"
    scope_warehouse_field = "goods_receipt__warehouse"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        data = serializer.validated_data
        grn = lock_draft_parent(
            GoodsReceipt,
            organization_id=ctx.organization_id,
            parent_id=data["goods_receipt"].id,
            label="goods receipt",
        )
        po_item = (
            PurchaseOrderItem.objects.select_for_update()
            .filter(organization_id=ctx.organization_id, pk=data["purchase_order_item"].id)
            .first()
        )
        if po_item is None:
            raise NotFoundError("Purchase order item not found.")
        if po_item.purchase_order_id != grn.purchase_order_id:
            raise ValidationAppError(
                "Purchase order item does not belong to the receipt's purchase order.",
                field_errors={"purchase_order_item": ["Must belong to the receipt's purchase order."]},
            )
        if data["variant"].id != po_item.variant_id:
            raise ValidationAppError(
                "Variant must match the linked purchase order item.",
                field_errors={"variant": ["Must match purchase_order_item variant."]},
            )
        accepted = data["accepted_base_qty"]
        rejected = data.get("rejected_base_qty", Decimal("0.000000"))
        if accepted < 0 or rejected < 0 or (accepted == 0 and rejected == 0):
            raise ValidationAppError(
                "Accepted and rejected quantities must be non-negative with a positive total."
            )
        if data["recognized_unit_cost"] < 0:
            raise ValidationAppError("recognized_unit_cost must be non-negative.")
        return serializer.save(organization_id=ctx.organization_id)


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
    scope_branch_field = "purchase_return__branch"
    scope_warehouse_field = "purchase_return__warehouse"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        lock_draft_parent(
            PurchaseReturn,
            organization_id=ctx.organization_id,
            parent_id=serializer.validated_data["purchase_return"].id,
            label="purchase return",
        )
        return serializer.save(organization_id=ctx.organization_id)
