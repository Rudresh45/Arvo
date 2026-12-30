# api.py - Exposes tenant-scoped stock balance, ledger read, count, transfer, and adjustment APIs.
from typing import Any

from rest_framework import serializers

from apps.inventory.models import (
    StockAdjustment,
    StockAdjustmentItem,
    StockBalance,
    StockCount,
    StockCountItem,
    StockMovement,
    StockTransfer,
    StockTransferItem,
)
from common.api.doc_lines import lock_draft_parent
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
    scope_warehouse_field = "warehouse"


class StockMovementListView(TenantReadOnlyListView):
    model = StockMovement
    serializer_class = StockMovementSerializer
    read_permission = "inventory.movement.read"
    ordering = ("-posted_at", "id")
    scope_warehouse_field = "warehouse"


class StockCountListCreateView(TenantListCreateView):
    model = StockCount
    serializer_class = StockCountSerializer
    read_permission = "inventory.count.read"
    write_permission = "inventory.count.manage"
    scope_warehouse_field = "warehouse"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, requested_by_id=ctx.membership_id)


class StockCountDetailView(TenantDetailView):
    model = StockCount
    serializer_class = StockCountSerializer
    read_permission = "inventory.count.read"
    write_permission = "inventory.count.manage"
    editable_statuses = ("DRAFT",)
    scope_warehouse_field = "warehouse"


class StockTransferListCreateView(TenantListCreateView):
    model = StockTransfer
    serializer_class = StockTransferSerializer
    read_permission = "inventory.transfer.read"
    write_permission = "inventory.transfer.manage"
    scope_warehouse_fields = ("from_warehouse", "to_warehouse")

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, requested_by_id=ctx.membership_id)


class StockTransferDetailView(TenantDetailView):
    model = StockTransfer
    serializer_class = StockTransferSerializer
    read_permission = "inventory.transfer.read"
    write_permission = "inventory.transfer.manage"
    editable_statuses = ("DRAFT",)
    scope_warehouse_fields = ("from_warehouse", "to_warehouse")


class StockAdjustmentListCreateView(TenantListCreateView):
    model = StockAdjustment
    serializer_class = StockAdjustmentSerializer
    read_permission = "inventory.adjustment.read"
    write_permission = "inventory.adjustment.manage"
    scope_warehouse_field = "warehouse"


class StockAdjustmentDetailView(TenantDetailView):
    model = StockAdjustment
    serializer_class = StockAdjustmentSerializer
    read_permission = "inventory.adjustment.read"
    write_permission = "inventory.adjustment.manage"
    editable_statuses = ("DRAFT",)
    scope_warehouse_field = "warehouse"


class StockCountItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockCountItem
        fields = ("id", "count", "variant", "snapshot_qty", "counted_qty", "snapshot_version", "difference_qty", "reason")
        read_only_fields = ("id", "snapshot_version", "difference_qty")


class StockTransferItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockTransferItem
        fields = ("id", "transfer", "variant", "requested_qty", "issued_qty", "received_qty", "unit_cost")
        read_only_fields = ("id", "issued_qty", "received_qty", "unit_cost")


class StockAdjustmentItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockAdjustmentItem
        fields = ("id", "adjustment", "variant", "delta_qty", "approved_unit_cost", "reason")
        read_only_fields = ("id",)


class StockCountItemListCreateView(TenantListCreateView):
    model = StockCountItem
    serializer_class = StockCountItemSerializer
    read_permission = "inventory.count.read"
    write_permission = "inventory.count.manage"
    scope_warehouse_field = "count__warehouse"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        lock_draft_parent(
            StockCount,
            organization_id=ctx.organization_id,
            parent_id=serializer.validated_data["count"].id,
            label="stock count",
        )
        return serializer.save(organization_id=ctx.organization_id)


class StockTransferItemListCreateView(TenantListCreateView):
    model = StockTransferItem
    serializer_class = StockTransferItemSerializer
    read_permission = "inventory.transfer.read"
    write_permission = "inventory.transfer.manage"
    scope_warehouse_fields = ("transfer__from_warehouse", "transfer__to_warehouse")

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        lock_draft_parent(
            StockTransfer,
            organization_id=ctx.organization_id,
            parent_id=serializer.validated_data["transfer"].id,
            label="stock transfer",
        )
        return serializer.save(organization_id=ctx.organization_id)


class StockAdjustmentItemListCreateView(TenantListCreateView):
    model = StockAdjustmentItem
    serializer_class = StockAdjustmentItemSerializer
    read_permission = "inventory.adjustment.read"
    write_permission = "inventory.adjustment.manage"
    scope_warehouse_field = "adjustment__warehouse"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        lock_draft_parent(
            StockAdjustment,
            organization_id=ctx.organization_id,
            parent_id=serializer.validated_data["adjustment"].id,
            label="stock adjustment",
        )
        return serializer.save(organization_id=ctx.organization_id)
