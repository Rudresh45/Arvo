# models.py - Defines purchase requisitions, orders, goods receipts, and purchase returns.
from decimal import Decimal
from typing import ClassVar

from django.db import models
from django.db.models import F, Q

from common.db.base_models import TenantScopedModel
from common.db.doc_models import DocumentHeaderModel, DocumentLineModel, FinancialDocTotalsMixin


class PurchaseRequisition(DocumentHeaderModel):
    warehouse = models.ForeignKey(
        "tenancy.Warehouse", on_delete=models.PROTECT, related_name="purchase_requisitions"
    )
    requested_by = models.ForeignKey(
        "tenancy.Membership", on_delete=models.PROTECT, related_name="purchase_requisitions"
    )
    need_by = models.DateField(null=True, blank=True)
    reason = models.TextField(default="", blank=True)

    class Meta:
        db_table = "purchase_requisitions"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="preq_org_id_uniq"),
        ]


class PurchaseRequisitionItem(TenantScopedModel):
    requisition = models.ForeignKey(PurchaseRequisition, on_delete=models.PROTECT, related_name="items")
    line_no = models.PositiveIntegerField()
    variant = models.ForeignKey(
        "masters.ProductVariant", on_delete=models.PROTECT, related_name="requisition_items"
    )
    uom = models.ForeignKey(
        "masters.UnitOfMeasure", on_delete=models.PROTECT, related_name="requisition_items"
    )
    quantity = models.DecimalField(max_digits=20, decimal_places=6)
    base_qty = models.DecimalField(max_digits=20, decimal_places=6)
    uom_factor = models.DecimalField(max_digits=20, decimal_places=6, default=Decimal("1.000000"))
    approved_base_qty = models.DecimalField(max_digits=20, decimal_places=6, null=True, blank=True)

    class Meta:
        db_table = "purchase_requisition_items"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="preqi_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "requisition", "line_no"], name="preqi_line_uniq"),
            models.CheckConstraint(
                condition=Q(quantity__gt=0) & Q(base_qty__gt=0) & Q(uom_factor__gt=0),
                name="preqi_positive_qtys",
            ),
        ]


class PurchaseOrder(DocumentHeaderModel, FinancialDocTotalsMixin):
    supplier = models.ForeignKey("masters.Supplier", on_delete=models.PROTECT, related_name="purchase_orders")
    requisition = models.ForeignKey(
        PurchaseRequisition, on_delete=models.PROTECT, null=True, blank=True, related_name="purchase_orders"
    )
    expected_date = models.DateField(null=True, blank=True)
    supplier_snapshot = models.JSONField(default=dict, blank=True)
    delivery_address_snapshot = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "purchase_orders"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="po_org_id_uniq"),
            models.CheckConstraint(condition=Q(currency="INR"), name="po_v1_inr_only"),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["organization", "supplier", "document_date"], name="po_org_supp_date_idx"),
        ]


class PurchaseOrderItem(DocumentLineModel):
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.PROTECT, related_name="items")
    requisition_item = models.ForeignKey(
        PurchaseRequisitionItem, on_delete=models.PROTECT, null=True, blank=True, related_name="po_items"
    )
    destination_warehouse = models.ForeignKey(
        "tenancy.Warehouse", on_delete=models.PROTECT, related_name="purchase_order_items"
    )
    cancelled_base_qty = models.DecimalField(
        max_digits=20, decimal_places=6, default=Decimal("0.000000")
    )

    class Meta:
        db_table = "purchase_order_items"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="poi_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "purchase_order", "line_no"], name="poi_line_uniq"
            ),
            models.CheckConstraint(
                condition=Q(quantity__gt=0)
                & Q(uom_factor__gt=0)
                & Q(base_qty__gt=0)
                & Q(unit_price__gte=0)
                & Q(cancelled_base_qty__gte=0)
                & Q(cancelled_base_qty__lte=F("base_qty")),
                name="poi_valid_amounts",
            ),
        ]


class GoodsReceipt(DocumentHeaderModel):
    purchase_order = models.ForeignKey(
        PurchaseOrder, on_delete=models.PROTECT, related_name="goods_receipts"
    )
    warehouse = models.ForeignKey(
        "tenancy.Warehouse", on_delete=models.PROTECT, related_name="goods_receipts"
    )
    supplier_delivery_ref = models.CharField(max_length=80, default="", blank=True)
    actual_received_at = models.DateTimeField(null=True, blank=True)
    posting_id = models.UUIDField(null=True, blank=True)

    class Meta:
        db_table = "goods_receipts"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="grn_org_id_uniq"),
        ]


class GoodsReceiptItem(TenantScopedModel):
    goods_receipt = models.ForeignKey(GoodsReceipt, on_delete=models.PROTECT, related_name="items")
    purchase_order_item = models.ForeignKey(
        PurchaseOrderItem, on_delete=models.PROTECT, related_name="receipt_items"
    )
    variant = models.ForeignKey(
        "masters.ProductVariant", on_delete=models.PROTECT, related_name="receipt_items"
    )
    line_no = models.PositiveIntegerField()
    accepted_base_qty = models.DecimalField(max_digits=20, decimal_places=6)
    rejected_base_qty = models.DecimalField(
        max_digits=20, decimal_places=6, default=Decimal("0.000000")
    )
    recognized_unit_cost = models.DecimalField(max_digits=20, decimal_places=2)

    class Meta:
        db_table = "goods_receipt_items"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="grni_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "goods_receipt", "line_no"], name="grni_line_uniq"
            ),
            models.CheckConstraint(
                condition=Q(accepted_base_qty__gte=0)
                & Q(rejected_base_qty__gte=0)
                & (Q(accepted_base_qty__gt=0) | Q(rejected_base_qty__gt=0))
                & Q(recognized_unit_cost__gte=0),
                name="grni_valid_qtys",
            ),
        ]


class PurchaseReturn(DocumentHeaderModel):
    supplier = models.ForeignKey("masters.Supplier", on_delete=models.PROTECT, related_name="purchase_returns")
    goods_receipt = models.ForeignKey(
        GoodsReceipt, on_delete=models.PROTECT, related_name="purchase_returns"
    )
    warehouse = models.ForeignKey(
        "tenancy.Warehouse", on_delete=models.PROTECT, related_name="purchase_returns"
    )
    reason = models.TextField()
    posting_id = models.UUIDField(null=True, blank=True)

    class Meta:
        db_table = "purchase_returns"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="pret_org_id_uniq"),
        ]


class PurchaseReturnItem(TenantScopedModel):
    purchase_return = models.ForeignKey(PurchaseReturn, on_delete=models.PROTECT, related_name="items")
    goods_receipt_item = models.ForeignKey(
        GoodsReceiptItem, on_delete=models.PROTECT, related_name="return_items"
    )
    variant = models.ForeignKey(
        "masters.ProductVariant", on_delete=models.PROTECT, related_name="purchase_return_items"
    )
    line_no = models.PositiveIntegerField()
    base_qty = models.DecimalField(max_digits=20, decimal_places=6)
    unit_cost = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)

    class Meta:
        db_table = "purchase_return_items"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="preti_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "purchase_return", "line_no"], name="preti_line_uniq"
            ),
            models.CheckConstraint(condition=Q(base_qty__gt=0), name="preti_positive_qty"),
        ]
