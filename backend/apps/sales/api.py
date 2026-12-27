# api.py - Exposes tenant-scoped quotations, sales orders, reservations, deliveries, and returns APIs.
from typing import Any

from rest_framework import serializers

from apps.sales.models import Delivery, Quotation, SalesOrder, SalesReturn, StockReservation
from common.api.tenant_views import (
    TenantContext,
    TenantDetailView,
    TenantListCreateView,
    TenantReadOnlyListView,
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


class SalesReturnSerializer(serializers.ModelSerializer):
    class Meta:
        model = SalesReturn
        fields = ("id", "branch", "number", "document_date", "status", "currency", "configuration", "customer", "delivery", "warehouse", "reason", "version")
        read_only_fields = ("id", "status", "version")


class QuotationListCreateView(TenantListCreateView):
    model = Quotation
    serializer_class = QuotationSerializer
    read_permission = "sales.quotation.read"
    write_permission = "sales.quotation.manage"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class SalesOrderListCreateView(TenantListCreateView):
    model = SalesOrder
    serializer_class = SalesOrderSerializer
    read_permission = "sales.order.read"
    write_permission = "sales.order.manage"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class SalesOrderDetailView(TenantDetailView):
    model = SalesOrder
    serializer_class = SalesOrderSerializer
    read_permission = "sales.order.read"
    write_permission = "sales.order.manage"


class StockReservationListView(TenantReadOnlyListView):
    model = StockReservation
    serializer_class = StockReservationSerializer
    read_permission = "sales.reservation.read"


class DeliveryListCreateView(TenantListCreateView):
    model = Delivery
    serializer_class = DeliverySerializer
    read_permission = "sales.delivery.read"
    write_permission = "sales.delivery.manage"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class SalesReturnListCreateView(TenantListCreateView):
    model = SalesReturn
    serializer_class = SalesReturnSerializer
    read_permission = "sales.return.read"
    write_permission = "sales.return.manage"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)
