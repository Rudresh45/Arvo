# doc_models.py - Defines reusable abstract header, totals, and line models for ERP documents.
from decimal import Decimal

from django.db import models

from common.db.base_models import TenantScopedModel


class DocumentHeaderModel(TenantScopedModel):
    branch = models.ForeignKey(
        "tenancy.Branch",
        on_delete=models.PROTECT,
        related_name="%(app_label)s_%(class)s_set",
    )
    number = models.CharField(max_length=50, null=True, blank=True)
    document_date = models.DateField()
    status = models.CharField(max_length=32, default="DRAFT")
    currency = models.CharField(max_length=3, default="INR")
    configuration = models.ForeignKey(
        "configuration.ConfigurationVersion",
        on_delete=models.PROTECT,
        related_name="%(app_label)s_%(class)s_set",
    )
    created_by = models.ForeignKey(
        "tenancy.Membership",
        on_delete=models.PROTECT,
        related_name="%(app_label)s_%(class)s_created",
    )
    approved_by = models.ForeignKey(
        "tenancy.Membership",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="%(app_label)s_%(class)s_approved",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(default="", blank=True)
    custom_data = models.JSONField(default=dict, blank=True)

    class Meta:
        abstract = True


class FinancialDocTotalsMixin(models.Model):
    subtotal = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    discount_total = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    freight_total = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    taxable_total = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    tax_total = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    round_off = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    grand_total = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    price_policy_version = models.CharField(max_length=40, default="", blank=True)
    tax_snapshot = models.JSONField(default=dict, blank=True)

    class Meta:
        abstract = True


class DocumentLineModel(TenantScopedModel):
    line_no = models.PositiveIntegerField()
    variant = models.ForeignKey(
        "masters.ProductVariant",
        on_delete=models.PROTECT,
        related_name="%(app_label)s_%(class)s_set",
    )
    description = models.CharField(max_length=240, default="", blank=True)
    uom = models.ForeignKey(
        "masters.UnitOfMeasure",
        on_delete=models.PROTECT,
        related_name="%(app_label)s_%(class)s_set",
    )
    quantity = models.DecimalField(max_digits=20, decimal_places=6)
    uom_factor = models.DecimalField(max_digits=20, decimal_places=6, default=Decimal("1.000000"))
    base_qty = models.DecimalField(max_digits=20, decimal_places=6)
    unit_price = models.DecimalField(max_digits=20, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    taxable_amount = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    tax_snapshot = models.JSONField(default=dict, blank=True)
    tax_amount = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    line_total = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))

    class Meta:
        abstract = True
