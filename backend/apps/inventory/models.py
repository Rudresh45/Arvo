# models.py - Defines stock balances, immutable movements, counts, transfers, and adjustments.
from decimal import Decimal
from typing import ClassVar

from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from common.db.base_models import TenantScopedModel


class MovementKind(models.TextChoices):
    OPENING = "OPENING", "Opening"
    RECEIPT = "RECEIPT", "Receipt"
    ISSUE = "ISSUE", "Issue"
    TRANSFER_OUT = "TRANSFER_OUT", "Transfer Out"
    TRANSFER_IN = "TRANSFER_IN", "Transfer In"
    SALES_RETURN = "SALES_RETURN", "Sales Return"
    PURCHASE_RETURN = "PURCHASE_RETURN", "Purchase Return"
    ADJUSTMENT = "ADJUSTMENT", "Adjustment"
    VALUE_ADJUST = "VALUE_ADJUST", "Value Adjustment"


class StockCountStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    COUNTING = "COUNTING", "Counting"
    REVIEWED = "REVIEWED", "Reviewed"
    POSTED = "POSTED", "Posted"
    CANCELLED = "CANCELLED", "Cancelled"


class StockTransferStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    APPROVED = "APPROVED", "Approved"
    IN_TRANSIT = "IN_TRANSIT", "In Transit"
    RECEIVED = "RECEIVED", "Received"
    CANCELLED = "CANCELLED", "Cancelled"


class StockAdjustmentStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    APPROVED = "APPROVED", "Approved"
    POSTED = "POSTED", "Posted"
    CANCELLED = "CANCELLED", "Cancelled"


class StockBalance(TenantScopedModel):
    warehouse = models.ForeignKey(
        "tenancy.Warehouse",
        on_delete=models.PROTECT,
        related_name="stock_balances",
    )
    variant = models.ForeignKey(
        "masters.ProductVariant",
        on_delete=models.PROTECT,
        related_name="stock_balances",
    )
    on_hand = models.DecimalField(max_digits=20, decimal_places=6, default=Decimal("0.000000"))
    reserved = models.DecimalField(max_digits=20, decimal_places=6, default=Decimal("0.000000"))
    inventory_value = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    avg_unit_cost = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    last_movement_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "stock_balances"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="stock_bal_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "warehouse", "variant"],
                name="stock_bal_org_wh_var_uniq",
            ),
            models.CheckConstraint(
                condition=Q(on_hand__gte=0) & Q(reserved__gte=0) & Q(reserved__lte=F("on_hand")),
                name="stock_bal_valid_quantities",
            ),
            models.CheckConstraint(
                condition=Q(inventory_value__gte=0) & (Q(on_hand__gt=0) | Q(inventory_value=0)),
                name="stock_bal_valid_value",
            ),
        ]


class StockMovement(TenantScopedModel):
    warehouse = models.ForeignKey(
        "tenancy.Warehouse",
        on_delete=models.PROTECT,
        related_name="stock_movements",
    )
    variant = models.ForeignKey(
        "masters.ProductVariant",
        on_delete=models.PROTECT,
        related_name="stock_movements",
    )
    base_qty_delta = models.DecimalField(max_digits=20, decimal_places=6)
    value_delta = models.DecimalField(max_digits=20, decimal_places=2)
    unit_cost = models.DecimalField(max_digits=20, decimal_places=2)
    movement_kind = models.CharField(max_length=32, choices=MovementKind.choices)
    effective_date = models.DateField()
    posted_at = models.DateTimeField(default=timezone.now)
    posting_id = models.UUIDField()
    reversal_of = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="reversals",
    )

    class Meta:
        db_table = "stock_movements"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="stock_mov_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "reversal_of"],
                condition=Q(reversal_of__isnull=False),
                name="stock_mov_one_reversal_uniq",
            ),
            models.CheckConstraint(
                condition=~Q(base_qty_delta=0) | Q(movement_kind=MovementKind.VALUE_ADJUST),
                name="stock_mov_nonzero_qty",
            ),
            models.CheckConstraint(
                condition=Q(reversal_of__isnull=True) | ~Q(reversal_of=F("id")),
                name="stock_mov_no_self_reversal",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["organization", "warehouse", "variant", "effective_date", "posted_at"],
                name="stock_mov_ledger_idx",
            ),
            models.Index(fields=["organization", "posting_id"], name="stock_mov_posting_idx"),
        ]


class StockCount(TenantScopedModel):
    number = models.CharField(max_length=50)
    warehouse = models.ForeignKey(
        "tenancy.Warehouse",
        on_delete=models.PROTECT,
        related_name="stock_counts",
    )
    count_date = models.DateField()
    status = models.CharField(
        max_length=24,
        choices=StockCountStatus.choices,
        default=StockCountStatus.DRAFT,
    )
    requested_by = models.ForeignKey(
        "tenancy.Membership",
        on_delete=models.PROTECT,
        related_name="requested_counts",
    )
    approved_by = models.ForeignKey(
        "tenancy.Membership",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="approved_counts",
    )
    posting_id = models.UUIDField(null=True, blank=True)

    class Meta:
        db_table = "stock_counts"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="stock_cnt_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "number"], name="stock_cnt_org_num_uniq"),
        ]


class StockCountItem(TenantScopedModel):
    count = models.ForeignKey(StockCount, on_delete=models.PROTECT, related_name="items")
    variant = models.ForeignKey(
        "masters.ProductVariant",
        on_delete=models.PROTECT,
        related_name="count_items",
    )
    snapshot_qty = models.DecimalField(max_digits=20, decimal_places=6)
    counted_qty = models.DecimalField(max_digits=20, decimal_places=6, null=True, blank=True)
    snapshot_version = models.PositiveBigIntegerField(default=1)
    difference_qty = models.DecimalField(max_digits=20, decimal_places=6, null=True, blank=True)
    reason = models.CharField(max_length=200, default="", blank=True)

    class Meta:
        db_table = "stock_count_items"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["organization", "count", "variant"],
                name="stock_cnt_items_uniq",
            ),
            models.CheckConstraint(
                condition=Q(counted_qty__isnull=True) | Q(counted_qty__gte=0),
                name="stock_cnt_items_non_neg",
            ),
        ]


class StockTransfer(TenantScopedModel):
    number = models.CharField(max_length=50)
    from_warehouse = models.ForeignKey(
        "tenancy.Warehouse",
        on_delete=models.PROTECT,
        related_name="transfers_out",
    )
    to_warehouse = models.ForeignKey(
        "tenancy.Warehouse",
        on_delete=models.PROTECT,
        related_name="transfers_in",
    )
    transfer_date = models.DateField()
    status = models.CharField(
        max_length=24,
        choices=StockTransferStatus.choices,
        default=StockTransferStatus.DRAFT,
    )
    requested_by = models.ForeignKey(
        "tenancy.Membership",
        on_delete=models.PROTECT,
        related_name="requested_transfers",
    )
    approved_by = models.ForeignKey(
        "tenancy.Membership",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="approved_transfers",
    )

    class Meta:
        db_table = "stock_transfers"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="stock_trf_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "number"], name="stock_trf_org_num_uniq"),
            models.CheckConstraint(
                condition=~Q(from_warehouse=F("to_warehouse")),
                name="stock_trf_distinct_warehouses",
            ),
        ]


class StockTransferItem(TenantScopedModel):
    transfer = models.ForeignKey(StockTransfer, on_delete=models.PROTECT, related_name="items")
    variant = models.ForeignKey(
        "masters.ProductVariant",
        on_delete=models.PROTECT,
        related_name="transfer_items",
    )
    requested_qty = models.DecimalField(max_digits=20, decimal_places=6)
    issued_qty = models.DecimalField(max_digits=20, decimal_places=6, default=Decimal("0.000000"))
    received_qty = models.DecimalField(max_digits=20, decimal_places=6, default=Decimal("0.000000"))
    unit_cost = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)

    class Meta:
        db_table = "stock_transfer_items"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["organization", "transfer", "variant"],
                name="stock_trf_items_uniq",
            ),
            models.CheckConstraint(
                condition=Q(requested_qty__gt=0)
                & Q(issued_qty__gte=0)
                & Q(received_qty__gte=0)
                & Q(issued_qty__lte=F("requested_qty"))
                & Q(received_qty__lte=F("issued_qty")),
                name="stock_trf_items_valid_qtys",
            ),
        ]


class StockAdjustment(TenantScopedModel):
    number = models.CharField(max_length=50)
    warehouse = models.ForeignKey(
        "tenancy.Warehouse",
        on_delete=models.PROTECT,
        related_name="stock_adjustments",
    )
    adjustment_date = models.DateField()
    reason = models.TextField()
    status = models.CharField(
        max_length=24,
        choices=StockAdjustmentStatus.choices,
        default=StockAdjustmentStatus.DRAFT,
    )
    approved_by = models.ForeignKey(
        "tenancy.Membership",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="approved_adjustments",
    )
    posting_id = models.UUIDField(null=True, blank=True)

    class Meta:
        db_table = "stock_adjustments"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="stock_adj_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "number"], name="stock_adj_org_num_uniq"),
        ]


class StockAdjustmentItem(TenantScopedModel):
    adjustment = models.ForeignKey(StockAdjustment, on_delete=models.PROTECT, related_name="items")
    variant = models.ForeignKey(
        "masters.ProductVariant",
        on_delete=models.PROTECT,
        related_name="adjustment_items",
    )
    delta_qty = models.DecimalField(max_digits=20, decimal_places=6)
    approved_unit_cost = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    reason = models.CharField(max_length=200, default="", blank=True)

    class Meta:
        db_table = "stock_adjustment_items"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["organization", "adjustment", "variant"],
                name="stock_adj_items_uniq",
            ),
        ]
