# models.py - Defines chart of accounts, fiscal periods, mappings, and immutable journal ledgers.
from decimal import Decimal
from typing import ClassVar

from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from common.db.base_models import TenantScopedModel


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
