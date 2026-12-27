# api.py - Exposes tenant-scoped stock balance, ledger read, count, transfer, and adjustment APIs.
from typing import Any

from rest_framework import serializers

from apps.inventory.models import (
    StockAdjustment,
    StockBalance,
    StockCount,
    StockMovement,
    StockTransfer,
)
from common.api.tenant_views import (
    TenantContext,
    TenantDetailView,
    TenantListCreateView,
    TenantReadOnlyListView,
)


class StockBalanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockBalance
        fields = (
            "id",
            "warehouse",
            "variant",
            "on_hand",
            "reserved",
            "inventory_value",
            "avg_unit_cost",
            "last_movement_at",
            "version",
        )
        read_only_fields = fields


class StockMovementSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockMovement
        fields = (
            "id",
            "warehouse",
            "variant",
            "base_qty_delta",
            "value_delta",
            "unit_cost",
            "movement_kind",
            "effective_date",
            "posted_at",
            "posting_id",
        )
        read_only_fields = fields


class StockCountSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockCount
        fields = ("id", "warehouse", "number", "count_date", "status", "requested_by", "version", "created_at")
        read_only_fields = ("id", "status", "requested_by", "version", "created_at")


class StockTransferSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockTransfer
        fields = (
            "id",
            "from_warehouse",
            "to_warehouse",
            "number",
            "transfer_date",
            "status",
            "requested_by",
            "version",
            "created_at",
        )
        read_only_fields = ("id", "status", "requested_by", "version", "created_at")


class StockAdjustmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockAdjustment
        fields = (
            "id",
            "warehouse",
            "number",
            "adjustment_date",
            "status",
            "reason",
            "version",
            "created_at",
        )
        read_only_fields = ("id", "status", "version", "created_at")


class StockBalanceListView(TenantReadOnlyListView):
    model = StockBalance
    serializer_class = StockBalanceSerializer
    read_permission = "inventory.stock.read"
    ordering = ("warehouse_id", "variant_id", "id")


class StockMovementListView(TenantReadOnlyListView):
    model = StockMovement
    serializer_class = StockMovementSerializer
    read_permission = "inventory.movement.read"
    ordering = ("-posted_at", "id")


class StockCountListCreateView(TenantListCreateView):
    model = StockCount
    serializer_class = StockCountSerializer
    read_permission = "inventory.count.read"
    write_permission = "inventory.count.manage"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, requested_by_id=ctx.membership_id)


class StockCountDetailView(TenantDetailView):
    model = StockCount
    serializer_class = StockCountSerializer
    read_permission = "inventory.count.read"
    write_permission = "inventory.count.manage"


class StockTransferListCreateView(TenantListCreateView):
    model = StockTransfer
    serializer_class = StockTransferSerializer
    read_permission = "inventory.transfer.read"
    write_permission = "inventory.transfer.manage"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, requested_by_id=ctx.membership_id)


class StockTransferDetailView(TenantDetailView):
    model = StockTransfer
    serializer_class = StockTransferSerializer
    read_permission = "inventory.transfer.read"
    write_permission = "inventory.transfer.manage"


class StockAdjustmentListCreateView(TenantListCreateView):
    model = StockAdjustment
    serializer_class = StockAdjustmentSerializer
    read_permission = "inventory.adjustment.read"
    write_permission = "inventory.adjustment.manage"


class StockAdjustmentDetailView(TenantDetailView):
    model = StockAdjustment
    serializer_class = StockAdjustmentSerializer
    read_permission = "inventory.adjustment.read"
    write_permission = "inventory.adjustment.manage"
