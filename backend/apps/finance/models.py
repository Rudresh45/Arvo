# models.py - Defines chart of accounts, fiscal periods, journals, billing documents, and settlement tables.
from decimal import Decimal
from typing import ClassVar

from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from common.db.base_models import TenantScopedModel
from common.db.doc_models import DocumentHeaderModel, DocumentLineModel, FinancialDocTotalsMixin


class AccountType(models.TextChoices):
    ASSET = "ASSET", "Asset"
    LIABILITY = "LIABILITY", "Liability"
    EQUITY = "EQUITY", "Equity"
    INCOME = "INCOME", "Income"
    EXPENSE = "EXPENSE", "Expense"


class FiscalPeriodStatus(models.TextChoices):
    OPEN = "OPEN", "Open"
    CLOSING = "CLOSING", "Closing"
    CLOSED = "CLOSED", "Closed"
    LOCKED = "LOCKED", "Locked"


class JournalStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    POSTED = "POSTED", "Posted"


class Account(TenantScopedModel):
    code = models.CharField(max_length=40)
    name = models.CharField(max_length=160)
    account_type = models.CharField(max_length=24, choices=AccountType.choices)
    parent = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="children",
    )
    posting_allowed = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    control_kind = models.CharField(max_length=32, null=True, blank=True)

    class Meta:
        db_table = "accounts"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="accounts_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "code"], name="accounts_org_code_uniq"),
            models.CheckConstraint(
                condition=Q(parent__isnull=True) | ~Q(parent=F("id")),
                name="accounts_no_self_parent",
            ),
        ]


class FiscalYear(TenantScopedModel):
    name = models.CharField(max_length=40)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(
        max_length=24,
        choices=FiscalPeriodStatus.choices,
        default=FiscalPeriodStatus.OPEN,
    )

    class Meta:
        db_table = "fiscal_years"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="fy_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "name"], name="fy_org_name_uniq"),
            models.CheckConstraint(
                condition=Q(start_date__lte=F("end_date")),
                name="fy_valid_dates",
            ),
        ]


class FiscalPeriod(TenantScopedModel):
    fiscal_year = models.ForeignKey(FiscalYear, on_delete=models.PROTECT, related_name="periods")
    period_name = models.CharField(max_length=40)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(
        max_length=24,
        choices=FiscalPeriodStatus.choices,
        default=FiscalPeriodStatus.OPEN,
    )
    closed_at = models.DateTimeField(null=True, blank=True)
    closed_by = models.ForeignKey(
        "tenancy.Membership",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="closed_periods",
    )

    class Meta:
        db_table = "fiscal_periods"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="fp_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "fiscal_year", "period_name"],
                name="fp_org_fy_name_uniq",
            ),
            models.CheckConstraint(
                condition=Q(start_date__lte=F("end_date")),
                name="fp_valid_dates",
            ),
        ]


class AccountMapping(TenantScopedModel):
    configuration = models.ForeignKey(
        "configuration.ConfigurationVersion",
        on_delete=models.PROTECT,
        related_name="account_mappings",
    )
    purpose = models.CharField(max_length=60)
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="mappings")
    category = models.ForeignKey(
        "masters.ProductCategory",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="account_mappings",
    )
    branch = models.ForeignKey(
        "tenancy.Branch",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="account_mappings",
    )

    class Meta:
        db_table = "account_mappings"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="acct_map_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "configuration", "purpose", "category", "branch"],
                nulls_distinct=False,
                name="acct_map_scope_uniq",
            ),
        ]


class JournalEntry(TenantScopedModel):
    branch = models.ForeignKey(
        "tenancy.Branch",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="journal_entries",
    )
    number = models.CharField(max_length=50)
    fiscal_period = models.ForeignKey(
        FiscalPeriod,
        on_delete=models.PROTECT,
        related_name="journal_entries",
    )
    posting_id = models.UUIDField()
    entry_date = models.DateField()
    posted_at = models.DateTimeField(default=timezone.now)
    currency = models.CharField(max_length=3, default="INR")
    description = models.TextField()
    status = models.CharField(
        max_length=16,
        choices=JournalStatus.choices,
        default=JournalStatus.DRAFT,
    )
    reversal_of = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="reversals",
    )
    posted_by = models.ForeignKey(
        "tenancy.Membership",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="posted_journals",
    )

    class Meta:
        db_table = "journal_entries"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="je_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "number"], name="je_org_num_uniq"),
            models.UniqueConstraint(
                fields=["organization", "reversal_of"],
                condition=Q(reversal_of__isnull=False),
                name="je_one_reversal_uniq",
            ),
            models.CheckConstraint(condition=Q(currency="INR"), name="je_v1_inr_only"),
            models.CheckConstraint(
                condition=Q(reversal_of__isnull=True) | ~Q(reversal_of=F("id")),
                name="je_no_self_reversal",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["organization", "fiscal_period", "entry_date"],
                name="je_org_period_date_idx",
            ),
        ]


class JournalEntryLine(TenantScopedModel):
    journal_entry = models.ForeignKey(
        JournalEntry,
        on_delete=models.PROTECT,
        related_name="lines",
    )
    line_no = models.PositiveIntegerField()
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="journal_lines")
    debit = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    credit = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    customer = models.ForeignKey(
        "masters.Customer",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="journal_lines",
    )
    supplier = models.ForeignKey(
        "masters.Supplier",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="journal_lines",
    )
    warehouse = models.ForeignKey(
        "tenancy.Warehouse",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="journal_lines",
    )
    description = models.TextField(default="", blank=True)

    class Meta:
        db_table = "journal_entry_lines"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="jl_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "journal_entry", "line_no"],
                name="jl_org_entry_line_uniq",
            ),
            models.CheckConstraint(
                condition=Q(debit__gte=0)
                & Q(credit__gte=0)
                & ((Q(debit__gt=0) & Q(credit=0)) | (Q(credit__gt=0) & Q(debit=0))),
                name="jl_exactly_one_positive_side",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["organization", "account", "journal_entry"], name="jl_org_acct_idx"),
        ]


class InvoiceStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    READY = "READY", "Ready"
    POSTED = "POSTED", "Posted"
    CREDITED = "CREDITED", "Credited"
    REVERSED = "REVERSED", "Reversed"


class OpenItemDirection(models.TextChoices):
    AR = "AR", "Receivable"
    AP = "AP", "Payable"


class OpenItemStatus(models.TextChoices):
    OPEN = "OPEN", "Open"
    PARTIAL = "PARTIAL", "Partial"
    SETTLED = "SETTLED", "Settled"


class PaymentDirection(models.TextChoices):
    INBOUND = "INBOUND", "Inbound"
    OUTBOUND = "OUTBOUND", "Outbound"


class AllocationAction(models.TextChoices):
    APPLY = "APPLY", "Apply"
    REVERSE = "REVERSE", "Reverse"


class OpenItemAdjustmentAction(models.TextChoices):
    CREDIT_NOTE = "CREDIT_NOTE", "Credit Note"
    DEBIT_NOTE = "DEBIT_NOTE", "Debit Note"
    REVERSAL = "REVERSAL", "Reversal"


class Invoice(DocumentHeaderModel, FinancialDocTotalsMixin):
    customer = models.ForeignKey("masters.Customer", on_delete=models.PROTECT, related_name="invoices")
    sales_order = models.ForeignKey(
        "sales.SalesOrder",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="invoices",
    )
    due_date = models.DateField()
    bill_to_snapshot = models.JSONField(default=dict, blank=True)
    ship_to_snapshot = models.JSONField(default=dict, blank=True)
    posting = models.ForeignKey(
        "posting.PostingRecord",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="invoices",
    )
    posted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "invoices"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="inv_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "number"],
                condition=Q(number__isnull=False),
                name="inv_org_num_uniq",
            ),
            models.CheckConstraint(condition=Q(currency="INR"), name="inv_v1_inr_only"),
            models.CheckConstraint(
                condition=Q(status__in=InvoiceStatus.values),
                name="inv_valid_status",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["organization", "customer", "due_date", "status"],
                name="inv_org_cust_due_stat_idx",
            ),
        ]


class InvoiceItem(DocumentLineModel):
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="items")
    delivery_item = models.ForeignKey(
        "sales.DeliveryItem",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="invoice_items",
    )
    sales_order_item = models.ForeignKey(
        "sales.SalesOrderItem",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="invoice_items",
    )

    class Meta:
        db_table = "invoice_items"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="invi_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "invoice", "line_no"],
                name="invi_line_uniq",
            ),
            models.CheckConstraint(
                condition=Q(quantity__gt=0) & Q(uom_factor__gt=0) & Q(base_qty__gt=0) & Q(unit_price__gte=0),
                name="invi_valid_amounts",
            ),
        ]


class SupplierBill(DocumentHeaderModel, FinancialDocTotalsMixin):
    supplier = models.ForeignKey("masters.Supplier", on_delete=models.PROTECT, related_name="supplier_bills")
    purchase_order = models.ForeignKey(
        "procurement.PurchaseOrder",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="supplier_bills",
    )
    supplier_invoice_number = models.CharField(max_length=100)
    supplier_invoice_date = models.DateField()
    supplier_fiscal_year = models.CharField(max_length=16, default="", blank=True)
    due_date = models.DateField()
    supplier_address_snapshot = models.JSONField(default=dict, blank=True)
    posting = models.ForeignKey(
        "posting.PostingRecord",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="supplier_bills",
    )

    class Meta:
        db_table = "supplier_bills"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="sbill_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "supplier", "supplier_invoice_number", "supplier_fiscal_year"],
                name="sbill_org_supp_inv_fy_uniq",
            ),
            models.CheckConstraint(condition=Q(currency="INR"), name="sbill_v1_inr_only"),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["organization", "supplier", "due_date", "status"],
                name="sbill_org_supp_due_stat_idx",
            ),
        ]


class SupplierBillItem(DocumentLineModel):
    supplier_bill = models.ForeignKey(SupplierBill, on_delete=models.PROTECT, related_name="items")
    purchase_order_item = models.ForeignKey(
        "procurement.PurchaseOrderItem",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="supplier_bill_items",
    )
    account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="supplier_bill_items",
    )

    class Meta:
        db_table = "supplier_bill_items"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="sbilli_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "supplier_bill", "line_no"],
                name="sbilli_line_uniq",
            ),
            models.CheckConstraint(
                condition=Q(quantity__gt=0) & Q(uom_factor__gt=0) & Q(base_qty__gt=0) & Q(unit_price__gte=0),
                name="sbilli_valid_amounts",
            ),
        ]


class BillMatch(TenantScopedModel):
    supplier_bill_item = models.ForeignKey(
        SupplierBillItem, on_delete=models.PROTECT, related_name="bill_matches"
    )
    goods_receipt_item = models.ForeignKey(
        "procurement.GoodsReceiptItem", on_delete=models.PROTECT, related_name="bill_matches"
    )
    matched_base_qty = models.DecimalField(max_digits=20, decimal_places=6)
    recognized_receipt_value = models.DecimalField(max_digits=20, decimal_places=2)
    billed_net_value = models.DecimalField(max_digits=20, decimal_places=2)
    variance_amount = models.DecimalField(max_digits=20, decimal_places=2)

    class Meta:
        db_table = "bill_matches"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="bmatch_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "supplier_bill_item", "goods_receipt_item"],
                name="bmatch_bill_grn_line_uniq",
            ),
            models.CheckConstraint(condition=Q(matched_base_qty__gt=0), name="bmatch_pos_qty"),
        ]


class CreditNote(DocumentHeaderModel, FinancialDocTotalsMixin):
    customer = models.ForeignKey("masters.Customer", on_delete=models.PROTECT, related_name="credit_notes")
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="credit_notes")
    sales_return = models.ForeignKey(
        "sales.SalesReturn",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="credit_notes",
    )
    reason = models.TextField()
    posting = models.ForeignKey(
        "posting.PostingRecord",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="credit_notes",
    )

    class Meta:
        db_table = "credit_notes"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="cn_org_id_uniq"),
            models.CheckConstraint(condition=Q(currency="INR"), name="cn_v1_inr_only"),
        ]


class CreditNoteItem(TenantScopedModel):
    credit_note = models.ForeignKey(CreditNote, on_delete=models.PROTECT, related_name="items")
    invoice_item = models.ForeignKey(InvoiceItem, on_delete=models.PROTECT, related_name="credit_note_items")
    sales_return_item = models.ForeignKey(
        "sales.SalesReturnItem",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="credit_note_items",
    )
    line_no = models.PositiveIntegerField()
    base_qty = models.DecimalField(max_digits=20, decimal_places=6, null=True, blank=True)
    net_amount = models.DecimalField(max_digits=20, decimal_places=2)
    tax_amount = models.DecimalField(max_digits=20, decimal_places=2)
    gross_amount = models.DecimalField(max_digits=20, decimal_places=2)

    class Meta:
        db_table = "credit_note_items"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="cni_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "credit_note", "line_no"],
                name="cni_line_uniq",
            ),
            models.CheckConstraint(
                condition=(Q(base_qty__isnull=True) | Q(base_qty__gt=0))
                & Q(net_amount__gte=0)
                & Q(tax_amount__gte=0)
                & Q(gross_amount__gte=0),
                name="cni_valid_amounts",
            ),
        ]


class PurchaseDebitNote(DocumentHeaderModel, FinancialDocTotalsMixin):
    supplier = models.ForeignKey(
        "masters.Supplier", on_delete=models.PROTECT, related_name="purchase_debit_notes"
    )
    supplier_bill = models.ForeignKey(
        SupplierBill, on_delete=models.PROTECT, related_name="debit_notes"
    )
    purchase_return = models.ForeignKey(
        "procurement.PurchaseReturn",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="debit_notes",
    )
    reason = models.TextField()
    posting = models.ForeignKey(
        "posting.PostingRecord",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="purchase_debit_notes",
    )

    class Meta:
        db_table = "purchase_debit_notes"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="pdn_org_id_uniq"),
            models.CheckConstraint(condition=Q(currency="INR"), name="pdn_v1_inr_only"),
        ]


class PurchaseDebitNoteItem(TenantScopedModel):
    debit_note = models.ForeignKey(PurchaseDebitNote, on_delete=models.PROTECT, related_name="items")
    supplier_bill_item = models.ForeignKey(
        SupplierBillItem, on_delete=models.PROTECT, related_name="debit_note_items"
    )
    purchase_return_item = models.ForeignKey(
        "procurement.PurchaseReturnItem",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="debit_note_items",
    )
    line_no = models.PositiveIntegerField()
    base_qty = models.DecimalField(max_digits=20, decimal_places=6, null=True, blank=True)
    net_amount = models.DecimalField(max_digits=20, decimal_places=2)
    tax_amount = models.DecimalField(max_digits=20, decimal_places=2)
    gross_amount = models.DecimalField(max_digits=20, decimal_places=2)

    class Meta:
        db_table = "purchase_debit_note_items"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="pdni_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "debit_note", "line_no"],
                name="pdni_line_uniq",
            ),
            models.CheckConstraint(
                condition=(Q(base_qty__isnull=True) | Q(base_qty__gt=0))
                & Q(net_amount__gte=0)
                & Q(tax_amount__gte=0)
                & Q(gross_amount__gte=0),
                name="pdni_valid_amounts",
            ),
        ]


class OpenItem(TenantScopedModel):
    direction = models.CharField(max_length=8, choices=OpenItemDirection.choices)
    invoice = models.ForeignKey(
        Invoice, on_delete=models.PROTECT, null=True, blank=True, related_name="open_items"
    )
    supplier_bill = models.ForeignKey(
        SupplierBill, on_delete=models.PROTECT, null=True, blank=True, related_name="open_items"
    )
    customer = models.ForeignKey(
        "masters.Customer", on_delete=models.PROTECT, null=True, blank=True, related_name="open_items"
    )
    supplier = models.ForeignKey(
        "masters.Supplier", on_delete=models.PROTECT, null=True, blank=True, related_name="open_items"
    )
    currency = models.CharField(max_length=3, default="INR")
    original_amount = models.DecimalField(max_digits=20, decimal_places=2)
    outstanding_amount = models.DecimalField(max_digits=20, decimal_places=2)
    issue_date = models.DateField()
    due_date = models.DateField()
    status = models.CharField(
        max_length=24, choices=OpenItemStatus.choices, default=OpenItemStatus.OPEN
    )

    class Meta:
        db_table = "open_items"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="oi_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "invoice"],
                condition=Q(invoice__isnull=False),
                name="oi_org_invoice_uniq",
            ),
            models.UniqueConstraint(
                fields=["organization", "supplier_bill"],
                condition=Q(supplier_bill__isnull=False),
                name="oi_org_sbill_uniq",
            ),
            models.CheckConstraint(condition=Q(currency="INR"), name="oi_v1_inr_only"),
            models.CheckConstraint(
                condition=Q(original_amount__gt=0)
                & Q(outstanding_amount__gte=0)
                & Q(outstanding_amount__lte=F("original_amount")),
                name="oi_valid_amounts",
            ),
            models.CheckConstraint(
                condition=(
                    Q(direction=OpenItemDirection.AR)
                    & Q(customer__isnull=False)
                    & Q(supplier__isnull=True)
                    & Q(invoice__isnull=False)
                    & Q(supplier_bill__isnull=True)
                )
                | (
                    Q(direction=OpenItemDirection.AP)
                    & Q(supplier__isnull=False)
                    & Q(customer__isnull=True)
                    & Q(supplier_bill__isnull=False)
                    & Q(invoice__isnull=True)
                ),
                name="oi_direction_party_source_ck",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["organization", "direction", "due_date", "id"],
                condition=Q(outstanding_amount__gt=0),
                name="oi_aging_open_idx",
            ),
        ]


class Payment(DocumentHeaderModel):
    direction = models.CharField(max_length=16, choices=PaymentDirection.choices)
    customer = models.ForeignKey(
        "masters.Customer", on_delete=models.PROTECT, null=True, blank=True, related_name="payments"
    )
    supplier = models.ForeignKey(
        "masters.Supplier", on_delete=models.PROTECT, null=True, blank=True, related_name="payments"
    )
    cash_bank_account = models.ForeignKey(
        Account, on_delete=models.PROTECT, related_name="payments"
    )
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    payment_method = models.CharField(max_length=24)
    external_ref = models.CharField(max_length=120, null=True, blank=True)
    value_date = models.DateField()
    posting = models.ForeignKey(
        "posting.PostingRecord",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="payments",
    )
    received_by = models.ForeignKey(
        "tenancy.Membership",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="received_payments",
    )

    class Meta:
        db_table = "payments"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="pay_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "payment_method", "external_ref"],
                condition=Q(external_ref__isnull=False),
                name="pay_org_method_extref_uniq",
            ),
            models.CheckConstraint(condition=Q(currency="INR"), name="pay_v1_inr_only"),
            models.CheckConstraint(condition=Q(amount__gt=0), name="pay_pos_amount"),
            models.CheckConstraint(
                condition=(Q(customer__isnull=False) & Q(supplier__isnull=True))
                | (Q(supplier__isnull=False) & Q(customer__isnull=True)),
                name="pay_exactly_one_party",
            ),
        ]


class PaymentAllocation(TenantScopedModel):
    payment = models.ForeignKey(Payment, on_delete=models.PROTECT, related_name="allocations")
    open_item = models.ForeignKey(OpenItem, on_delete=models.PROTECT, related_name="allocations")
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    allocation_date = models.DateField()
    action = models.CharField(max_length=16, choices=AllocationAction.choices)
    reversal_of = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="reversals",
    )
    posting = models.ForeignKey(
        "posting.PostingRecord",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="payment_allocations",
    )

    class Meta:
        db_table = "payment_allocations"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="palloc_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "reversal_of"],
                condition=Q(reversal_of__isnull=False),
                name="palloc_one_reversal_uniq",
            ),
            models.CheckConstraint(condition=Q(amount__gt=0), name="palloc_pos_amount"),
            models.CheckConstraint(
                condition=Q(reversal_of__isnull=True) | ~Q(reversal_of=F("id")),
                name="palloc_no_self_reversal",
            ),
        ]


class OpenItemAdjustment(TenantScopedModel):
    open_item = models.ForeignKey(OpenItem, on_delete=models.PROTECT, related_name="adjustments")
    credit_note = models.ForeignKey(
        CreditNote, on_delete=models.PROTECT, null=True, blank=True, related_name="open_item_adjustments"
    )
    debit_note = models.ForeignKey(
        PurchaseDebitNote,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="open_item_adjustments",
    )
    reversal_of = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="reversals",
    )
    action = models.CharField(max_length=20, choices=OpenItemAdjustmentAction.choices)
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    effective_date = models.DateField()
    posting = models.ForeignKey(
        "posting.PostingRecord",
        on_delete=models.PROTECT,
        related_name="open_item_adjustments",
    )

    class Meta:
        db_table = "open_item_adjustments"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="oiadj_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "reversal_of"],
                condition=Q(reversal_of__isnull=False),
                name="oiadj_one_reversal_uniq",
            ),
            models.CheckConstraint(condition=Q(amount__gt=0), name="oiadj_pos_amount"),
            models.CheckConstraint(
                condition=Q(reversal_of__isnull=True) | ~Q(reversal_of=F("id")),
                name="oiadj_no_self_reversal",
            ),
        ]


class DocumentCharge(TenantScopedModel):
    sales_order = models.ForeignKey(
        "sales.SalesOrder",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="document_charges",
    )
    purchase_order = models.ForeignKey(
        "procurement.PurchaseOrder",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="document_charges",
    )
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="document_charges",
    )
    supplier_bill = models.ForeignKey(
        SupplierBill,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="document_charges",
    )
    charge_code = models.CharField(max_length=32)
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    tax_code = models.ForeignKey(
        "taxation.TaxCode",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="document_charges",
    )
    tax_amount = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    allocation_snapshot = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "document_charges"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="dchg_org_id_uniq"),
            models.CheckConstraint(
                condition=Q(amount__gte=0) & Q(tax_amount__gte=0),
                name="dchg_non_neg_amounts",
            ),
        ]
