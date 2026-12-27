# models.py - Defines quotations, sales orders, stock reservations, deliveries, and sales returns.
from decimal import Decimal
from typing import ClassVar

from django.db import models
from django.db.models import F, Q

from common.db.base_models import TenantScopedModel
from common.db.doc_models import DocumentHeaderModel, DocumentLineModel, FinancialDocTotalsMixin


class Quotation(DocumentHeaderModel, FinancialDocTotalsMixin):
    customer = models.ForeignKey("masters.Customer", on_delete=models.PROTECT, related_name="quotations")
    price_list = models.ForeignKey(
        "masters.PriceList", on_delete=models.PROTECT, null=True, blank=True, related_name="quotations"
    )
    valid_until = models.DateField(null=True, blank=True)
    bill_to_snapshot = models.JSONField(default=dict, blank=True)
    ship_to_snapshot = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "quotations"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="quot_org_id_uniq"),
            models.CheckConstraint(condition=Q(currency="INR"), name="quot_v1_inr_only"),
        ]


class QuotationItem(DocumentLineModel):
    quotation = models.ForeignKey(Quotation, on_delete=models.PROTECT, related_name="items")

    class Meta:
        db_table = "quotation_items"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="quoti_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "quotation", "line_no"], name="quoti_line_uniq"),
            models.CheckConstraint(
                condition=Q(quantity__gt=0) & Q(uom_factor__gt=0) & Q(base_qty__gt=0) & Q(unit_price__gte=0),
                name="quoti_valid_amounts",
            ),
        ]


class SalesOrder(DocumentHeaderModel, FinancialDocTotalsMixin):
    customer = models.ForeignKey("masters.Customer", on_delete=models.PROTECT, related_name="sales_orders")
    quotation = models.ForeignKey(
        Quotation, on_delete=models.PROTECT, null=True, blank=True, related_name="sales_orders"
    )
    price_list = models.ForeignKey(
        "masters.PriceList", on_delete=models.PROTECT, null=True, blank=True, related_name="sales_orders"
    )
    requested_delivery_date = models.DateField(null=True, blank=True)
    bill_to_snapshot = models.JSONField(default=dict, blank=True)
    ship_to_snapshot = models.JSONField(default=dict, blank=True)
    credit_decision = models.JSONField(null=True, blank=True)

    class Meta:
        db_table = "sales_orders"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="so_org_id_uniq"),
            models.CheckConstraint(condition=Q(currency="INR"), name="so_v1_inr_only"),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["organization", "customer", "document_date"], name="so_org_cust_date_idx"),
        ]


class SalesOrderItem(DocumentLineModel):
    sales_order = models.ForeignKey(SalesOrder, on_delete=models.PROTECT, related_name="items")
    quotation_item = models.ForeignKey(
        QuotationItem, on_delete=models.PROTECT, null=True, blank=True, related_name="order_items"
    )
    fulfillment_warehouse = models.ForeignKey(
        "tenancy.Warehouse", on_delete=models.PROTECT, related_name="sales_order_items"
    )
    cancelled_base_qty = models.DecimalField(
        max_digits=20, decimal_places=6, default=Decimal("0.000000")
    )

    class Meta:
        db_table = "sales_order_items"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="soi_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "sales_order", "line_no"], name="soi_line_uniq"),
            models.CheckConstraint(
                condition=Q(quantity__gt=0)
                & Q(uom_factor__gt=0)
                & Q(base_qty__gt=0)
                & Q(unit_price__gte=0)
                & Q(cancelled_base_qty__gte=0)
                & Q(cancelled_base_qty__lte=F("base_qty")),
                name="soi_valid_amounts",
            ),
        ]


class StockReservation(TenantScopedModel):
    sales_order_item = models.ForeignKey(
        SalesOrderItem, on_delete=models.PROTECT, related_name="reservations"
    )
    warehouse = models.ForeignKey(
        "tenancy.Warehouse", on_delete=models.PROTECT, related_name="reservations"
    )
    variant = models.ForeignKey(
        "masters.ProductVariant", on_delete=models.PROTECT, related_name="reservations"
    )
    reserved_qty = models.DecimalField(max_digits=20, decimal_places=6)
    consumed_qty = models.DecimalField(max_digits=20, decimal_places=6, default=Decimal("0.000000"))
    released_qty = models.DecimalField(max_digits=20, decimal_places=6, default=Decimal("0.000000"))
    status = models.CharField(max_length=24, default="ACTIVE")
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "stock_reservations"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="sres_org_id_uniq"),
            models.CheckConstraint(
                condition=Q(reserved_qty__gt=0)
                & Q(consumed_qty__gte=0)
                & Q(released_qty__gte=0)
                & Q(consumed_qty__lte=F("reserved_qty"))
                & Q(released_qty__lte=F("reserved_qty")),
                name="sres_valid_qtys",
            ),
        ]


class Delivery(DocumentHeaderModel):
    sales_order = models.ForeignKey(SalesOrder, on_delete=models.PROTECT, related_name="deliveries")
    warehouse = models.ForeignKey("tenancy.Warehouse", on_delete=models.PROTECT, related_name="deliveries")
    scheduled_date = models.DateField(null=True, blank=True)
    dispatched_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    ship_to_snapshot = models.JSONField(default=dict, blank=True)
    transporter_reference = models.CharField(max_length=100, default="", blank=True)
    posting_id = models.UUIDField(null=True, blank=True)

    class Meta:
        db_table = "deliveries"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="del_org_id_uniq"),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["organization", "sales_order", "status"], name="del_org_so_status_idx"),
        ]


class DeliveryItem(TenantScopedModel):
    delivery = models.ForeignKey(Delivery, on_delete=models.PROTECT, related_name="items")
    sales_order_item = models.ForeignKey(
        SalesOrderItem, on_delete=models.PROTECT, related_name="delivery_items"
    )
    variant = models.ForeignKey(
        "masters.ProductVariant", on_delete=models.PROTECT, related_name="delivery_items"
    )
    line_no = models.PositiveIntegerField()
    base_qty = models.DecimalField(max_digits=20, decimal_places=6)
    unit_cost = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    reservation = models.ForeignKey(
        StockReservation, on_delete=models.PROTECT, null=True, blank=True, related_name="delivery_items"
    )

    class Meta:
        db_table = "delivery_items"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="deli_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "delivery", "line_no"], name="deli_line_uniq"),
            models.CheckConstraint(condition=Q(base_qty__gt=0), name="deli_positive_qty"),
        ]


class SalesReturn(DocumentHeaderModel):
    customer = models.ForeignKey("masters.Customer", on_delete=models.PROTECT, related_name="sales_returns")
    delivery = models.ForeignKey(
        Delivery, on_delete=models.PROTECT, null=True, blank=True, related_name="sales_returns"
    )
    warehouse = models.ForeignKey("tenancy.Warehouse", on_delete=models.PROTECT, related_name="sales_returns")
    reason = models.TextField()
    posting_id = models.UUIDField(null=True, blank=True)

    class Meta:
        db_table = "sales_returns"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="sret_org_id_uniq"),
        ]


class SalesReturnItem(TenantScopedModel):
    sales_return = models.ForeignKey(SalesReturn, on_delete=models.PROTECT, related_name="items")
    delivery_item = models.ForeignKey(
        DeliveryItem, on_delete=models.PROTECT, related_name="return_items"
    )
    variant = models.ForeignKey(
        "masters.ProductVariant", on_delete=models.PROTECT, related_name="sales_return_items"
    )
    line_no = models.PositiveIntegerField()
    base_qty = models.DecimalField(max_digits=20, decimal_places=6)
    disposition = models.CharField(max_length=32, default="RESTOCK")
    unit_cost = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)

    class Meta:
        db_table = "sales_return_items"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="sreti_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "sales_return", "line_no"], name="sreti_line_uniq"),
            models.CheckConstraint(condition=Q(base_qty__gt=0), name="sreti_positive_qty"),
        ]
