# api.py - Exposes sales headers, line items, reservations, deliveries, returns, and order confirmation.
from typing import Any
from uuid import UUID

from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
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
from common.api.errors import ConflictError, NotFoundError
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
        read_only_fields = ("id",)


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
        read_only_fields = ("id", "cancelled_base_qty")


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
    scope_branch_field = "branch"


class SalesOrderItemListCreateView(TenantListCreateView):
    model = SalesOrderItem
    serializer_class = SalesOrderItemSerializer
    read_permission = "sales.order.read"
    write_permission = "sales.order.manage"
    ordering = ("sales_order_id", "line_no", "id")


@method_decorator(csrf_protect, name="dispatch")
class ConfirmSalesOrderView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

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
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class DeliveryItemListCreateView(TenantListCreateView):
    model = DeliveryItem
    serializer_class = DeliveryItemSerializer
    read_permission = "sales.delivery.read"
    write_permission = "sales.delivery.manage"
    ordering = ("delivery_id", "line_no", "id")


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
