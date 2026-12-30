# api.py - Exposes sales headers, line items, reservations, deliveries, returns, and order confirmation.
from typing import Any
from uuid import UUID

from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, serializers, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.services import record_audit_event
from apps.sales.models import (
    Delivery,
    DeliveryItem,
    Quotation,
    QuotationItem,
    SalesOrder,
    SalesOrderItem,
    SalesReturn,
    SalesReturnItem,
    StockReservation,
)
from common.api.doc_lines import create_financial_doc_line, lock_draft_parent
from common.api.errors import (
    ConflictError,
    ErrorEnvelopeSerializer,
    NotFoundError,
    ValidationAppError,
)
from common.api.tenant_views import (
    TenantContext,
    TenantDetailView,
    TenantListCreateView,
    TenantReadOnlyListView,
    _assert_scoped_permission,
    tenant_request_scope,
)


class QuotationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Quotation
        fields = (
            "id",
            "branch",
            "number",
            "document_date",
            "valid_until",
            "status",
            "currency",
            "configuration",
            "customer",
            "price_list",
            "grand_total",
            "notes",
            "version",
        )
        read_only_fields = ("id", "status", "grand_total", "version")


class QuotationItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuotationItem
        fields = ("id", "quotation", "line_no", "variant", "description", "uom", "quantity", "uom_factor", "base_qty", "unit_price", "discount_amount", "taxable_amount", "tax_amount", "line_total")
        read_only_fields = ("id", "base_qty", "taxable_amount", "tax_amount", "line_total")


class SalesOrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = SalesOrder
        fields = (
            "id",
            "branch",
            "number",
            "document_date",
            "status",
            "currency",
            "configuration",
            "customer",
            "price_list",
            "grand_total",
            "notes",
            "version",
        )
        read_only_fields = ("id", "status", "grand_total", "version")


class SalesOrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = SalesOrderItem
        fields = ("id", "sales_order", "quotation_item", "fulfillment_warehouse", "line_no", "variant", "description", "uom", "quantity", "uom_factor", "base_qty", "unit_price", "discount_amount", "taxable_amount", "tax_amount", "line_total", "cancelled_base_qty")
        read_only_fields = ("id", "base_qty", "taxable_amount", "tax_amount", "line_total", "cancelled_base_qty")


class StockReservationSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockReservation
        fields = ("id", "sales_order_item", "warehouse", "variant", "reserved_qty", "consumed_qty", "released_qty", "status")
        read_only_fields = fields


class DeliverySerializer(serializers.ModelSerializer):
    class Meta:
        model = Delivery
        fields = ("id", "branch", "number", "document_date", "status", "currency", "configuration", "sales_order", "warehouse", "version")
        read_only_fields = ("id", "status", "version")

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        branch = attrs.get("branch", getattr(self.instance, "branch", None))
        warehouse = attrs.get("warehouse", getattr(self.instance, "warehouse", None))
        if branch is not None and warehouse is not None and warehouse.branch_id != branch.id:
            raise serializers.ValidationError({"warehouse": "Warehouse must belong to the selected branch."})
        return attrs


class DeliveryItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeliveryItem
        fields = ("id", "delivery", "sales_order_item", "variant", "line_no", "base_qty", "unit_cost", "reservation")
        read_only_fields = ("id", "unit_cost")


class SalesReturnSerializer(serializers.ModelSerializer):
    class Meta:
        model = SalesReturn
        fields = ("id", "branch", "number", "document_date", "status", "currency", "configuration", "customer", "delivery", "warehouse", "reason", "version")
        read_only_fields = ("id", "status", "version")

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        branch = attrs.get("branch", getattr(self.instance, "branch", None))
        warehouse = attrs.get("warehouse", getattr(self.instance, "warehouse", None))
        if branch is not None and warehouse is not None and warehouse.branch_id != branch.id:
            raise serializers.ValidationError({"warehouse": "Warehouse must belong to the selected branch."})
        return attrs


class SalesReturnItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = SalesReturnItem
        fields = ("id", "sales_return", "delivery_item", "variant", "line_no", "base_qty", "disposition", "unit_cost")
        read_only_fields = ("id", "unit_cost")


class QuotationListCreateView(TenantListCreateView):
    model = Quotation
    serializer_class = QuotationSerializer
    read_permission = "sales.quotation.read"
    write_permission = "sales.quotation.manage"
    scope_branch_field = "branch"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class QuotationItemListCreateView(TenantListCreateView):
    model = QuotationItem
    serializer_class = QuotationItemSerializer
    read_permission = "sales.quotation.read"
    write_permission = "sales.quotation.manage"
    ordering = ("quotation_id", "line_no", "id")
    scope_branch_field = "quotation__branch"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return create_financial_doc_line(
            serializer,
            organization_id=ctx.organization_id,
            header_model=Quotation,
            parent_field="quotation",
            label="quotation",
        )


class SalesOrderListCreateView(TenantListCreateView):
    model = SalesOrder
    serializer_class = SalesOrderSerializer
    read_permission = "sales.order.read"
    write_permission = "sales.order.manage"
    scope_branch_field = "branch"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class SalesOrderDetailView(TenantDetailView):
    model = SalesOrder
    serializer_class = SalesOrderSerializer
    read_permission = "sales.order.read"
    write_permission = "sales.order.manage"
    editable_statuses = ("DRAFT",)
    scope_branch_field = "branch"


class SalesOrderItemListCreateView(TenantListCreateView):
    model = SalesOrderItem
    serializer_class = SalesOrderItemSerializer
    read_permission = "sales.order.read"
    write_permission = "sales.order.manage"
    ordering = ("sales_order_id", "line_no", "id")
    scope_branch_field = "sales_order__branch"
    scope_warehouse_field = "fulfillment_warehouse"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return create_financial_doc_line(
            serializer,
            organization_id=ctx.organization_id,
            header_model=SalesOrder,
            parent_field="sales_order",
            label="sales order",
        )


@method_decorator(csrf_protect, name="dispatch")
class ConfirmSalesOrderView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @extend_schema(
        request=None,
        responses={200: SalesOrderSerializer, 409: ErrorEnvelopeSerializer},
    )
    def post(self, request: Request, pk: UUID) -> Response:
        with tenant_request_scope(request, permission_code="sales.order.confirm", allow_location_scoped=True) as ctx:
            order = (
                SalesOrder.objects.select_for_update()
                .filter(organization_id=ctx.organization_id, pk=pk)
                .first()
            )
            if order is None:
                raise NotFoundError()
            _assert_scoped_permission(ctx, "sales.order.confirm", branch_id=order.branch_id)
            if order.status != "DRAFT":
                raise ConflictError(f"Only DRAFT sales orders can be confirmed (got {order.status}).")
            if not SalesOrderItem.objects.filter(organization_id=ctx.organization_id, sales_order_id=order.id).exists():
                raise ConflictError("Sales order requires at least one line item before confirmation.")
            order.status = "CONFIRMED"
            order.version += 1
            order.save(update_fields=["status", "version", "updated_at"])
            record_audit_event(
                organization_id=ctx.organization_id,
                actor_user_id=ctx.user_id,
                actor_membership_id=ctx.membership_id,
                action="sales_orders.confirmed",
                target_type="sales_orders",
                target_id=str(order.pk),
                request_id=ctx.request_id,
            )
            return Response(SalesOrderSerializer(order).data, status=status.HTTP_200_OK)


class StockReservationListView(TenantReadOnlyListView):
    model = StockReservation
    serializer_class = StockReservationSerializer
    read_permission = "sales.reservation.read"
    scope_warehouse_field = "warehouse"


class DeliveryListCreateView(TenantListCreateView):
    model = Delivery
    serializer_class = DeliverySerializer
    read_permission = "sales.delivery.read"
    write_permission = "sales.delivery.manage"
    scope_branch_field = "branch"
    scope_warehouse_field = "warehouse"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        so = (
            SalesOrder.objects.select_for_update()
            .filter(
                organization_id=ctx.organization_id,
                pk=serializer.validated_data["sales_order"].id,
            )
            .first()
        )
        if so is None:
            raise NotFoundError("Sales order not found.")
        if so.status not in ("CONFIRMED", "PARTIAL"):
            raise ConflictError(
                f"Delivery requires CONFIRMED or PARTIAL sales order (got {so.status}).",
                error_code="invalid_document_state",
            )
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class DeliveryItemListCreateView(TenantListCreateView):
    model = DeliveryItem
    serializer_class = DeliveryItemSerializer
    read_permission = "sales.delivery.read"
    write_permission = "sales.delivery.manage"
    ordering = ("delivery_id", "line_no", "id")
    scope_branch_field = "delivery__branch"
    scope_warehouse_field = "delivery__warehouse"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        data = serializer.validated_data
        delivery = lock_draft_parent(
            Delivery,
            organization_id=ctx.organization_id,
            parent_id=data["delivery"].id,
            label="delivery",
        )
        so_item = (
            SalesOrderItem.objects.select_for_update()
            .filter(organization_id=ctx.organization_id, pk=data["sales_order_item"].id)
            .first()
        )
        if so_item is None:
            raise NotFoundError("Sales order item not found.")
        if so_item.sales_order_id != delivery.sales_order_id:
            raise ValidationAppError(
                "Sales order item does not belong to the delivery's sales order.",
                field_errors={"sales_order_item": ["Must belong to the delivery's sales order."]},
            )
        if data["variant"].id != so_item.variant_id:
            raise ValidationAppError(
                "Variant must match the linked sales order item.",
                field_errors={"variant": ["Must match sales_order_item variant."]},
            )
        reservation = data.get("reservation")
        if reservation is not None and (
            reservation.sales_order_item_id != so_item.id
            or reservation.warehouse_id != delivery.warehouse_id
            or reservation.variant_id != so_item.variant_id
        ):
            raise ValidationAppError(
                "Reservation must match the order line, delivery warehouse, and variant.",
                field_errors={"reservation": ["Mismatched stock reservation."]},
            )
        return serializer.save(organization_id=ctx.organization_id)


class SalesReturnListCreateView(TenantListCreateView):
    model = SalesReturn
    serializer_class = SalesReturnSerializer
    read_permission = "sales.return.read"
    write_permission = "sales.return.manage"
    scope_branch_field = "branch"
    scope_warehouse_field = "warehouse"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class SalesReturnItemListCreateView(TenantListCreateView):
    model = SalesReturnItem
    serializer_class = SalesReturnItemSerializer
    read_permission = "sales.return.read"
    write_permission = "sales.return.manage"
    ordering = ("sales_return_id", "line_no", "id")
    scope_branch_field = "sales_return__branch"
    scope_warehouse_field = "sales_return__warehouse"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        lock_draft_parent(
            SalesReturn,
            organization_id=ctx.organization_id,
            parent_id=serializer.validated_data["sales_return"].id,
            label="sales return",
        )
        return serializer.save(organization_id=ctx.organization_id)
