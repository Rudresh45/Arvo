# models.py - Defines effective-dated GST metadata, document sequences, and external provider state records.
from typing import ClassVar

from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from common.db.base_models import TenantScopedModel


class ExternalTaxStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    SUBMITTED = "SUBMITTED", "Submitted"
    UNKNOWN = "UNKNOWN", "Unknown"
    REGISTERED_NOT_POSTED = "REGISTERED_NOT_POSTED", "Registered Not Posted"
    REGISTERED = "REGISTERED", "Registered"
    REJECTED = "REJECTED", "Rejected"
    CANCELLED = "CANCELLED", "Cancelled"


class TaxRegistration(TenantScopedModel):
    branch = models.ForeignKey(
        "tenancy.Branch", on_delete=models.PROTECT, null=True, blank=True, related_name="tax_registrations"
    )
    gstin = models.CharField(max_length=15, null=True, blank=True)
    legal_name = models.CharField(max_length=240)
    state_code = models.CharField(max_length=10)
    tax_status = models.CharField(max_length=24, default="PENDING_VERIFICATION")
    registration_type = models.CharField(max_length=32, default="REGULAR")
    eligibility = models.JSONField(default=dict, blank=True)
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "tax_registrations"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="tax_reg_org_id_uniq"),
            models.CheckConstraint(
                condition=Q(effective_to__isnull=True) | Q(effective_to__gte=F("effective_from")),
                name="tax_reg_valid_dates",
            ),
        ]


class TaxCode(TenantScopedModel):
    code = models.CharField(max_length=40)
    hsn_sac = models.CharField(max_length=16, default="", blank=True)
    description = models.CharField(max_length=200, default="", blank=True)
    item_kind = models.CharField(max_length=24, default="GOODS")
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "tax_codes"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="tax_code_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "code"], name="tax_code_org_code_uniq"),
        ]


class TaxRate(TenantScopedModel):
    tax_code = models.ForeignKey(TaxCode, on_delete=models.PROTECT, related_name="rates")
    component = models.CharField(max_length=24)
    rate = models.DecimalField(max_digits=8, decimal_places=4)
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    treatment = models.CharField(max_length=32)
    approval_reference = models.CharField(max_length=100)

    class Meta:
        db_table = "tax_rates"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="tax_rate_org_id_uniq"),
            models.CheckConstraint(condition=Q(rate__gte=0), name="tax_rate_non_negative"),
            models.CheckConstraint(
                condition=Q(effective_to__isnull=True) | Q(effective_to__gte=F("effective_from")),
                name="tax_rate_valid_dates",
            ),
        ]


class DocumentSequence(TenantScopedModel):
    tax_profile = models.ForeignKey(
        TaxRegistration, on_delete=models.PROTECT, null=True, blank=True, related_name="sequences"
    )
    branch = models.ForeignKey(
        "tenancy.Branch", on_delete=models.PROTECT, null=True, blank=True, related_name="doc_sequences"
    )
    fiscal_year = models.ForeignKey(
        "finance.FiscalYear", on_delete=models.PROTECT, related_name="doc_sequences"
    )
    document_kind = models.CharField(max_length=32)
    prefix = models.CharField(max_length=20)
    next_number = models.PositiveBigIntegerField(default=1)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "document_sequences"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="dseq_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "tax_profile", "branch", "fiscal_year", "document_kind", "prefix"],
                nulls_distinct=False,
                name="dseq_scope_uniq",
            ),
            models.CheckConstraint(condition=Q(next_number__gte=1), name="dseq_next_num_pos"),
        ]


class ExternalTaxDocument(TenantScopedModel):
    tax_registration = models.ForeignKey(
        TaxRegistration, on_delete=models.PROTECT, related_name="external_documents"
    )
    document_kind = models.CharField(max_length=24)
    source_type = models.CharField(max_length=32)
    source_id = models.UUIDField()
    provider = models.CharField(max_length=40)
    request_hash = models.CharField(max_length=64)
    external_number = models.CharField(max_length=160, null=True, blank=True)
    ack_number = models.CharField(max_length=100, null=True, blank=True)
    status = models.CharField(
        max_length=32,
        choices=ExternalTaxStatus.choices,
        default=ExternalTaxStatus.PENDING,
    )
    registered_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "external_tax_documents"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="etax_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "source_type", "source_id", "document_kind"],
                name="etax_source_kind_uniq",
            ),
        ]


class ExternalTaxAttempt(TenantScopedModel):
    external_document = models.ForeignKey(
        ExternalTaxDocument, on_delete=models.PROTECT, related_name="attempts"
    )
    attempt_no = models.PositiveIntegerField()
    request_key = models.CharField(max_length=64)
    started_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(null=True, blank=True)
    outcome = models.CharField(max_length=32)
    correlation_reference = models.CharField(max_length=120, default="", blank=True)
    sanitized_response = models.JSONField(null=True, blank=True)

    class Meta:
        db_table = "external_tax_attempts"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["organization", "external_document", "attempt_no"],
                name="etax_attempt_uniq",
            ),
        ]


class TaxReportingExport(TenantScopedModel):
    tax_registration = models.ForeignKey(
        TaxRegistration, on_delete=models.PROTECT, related_name="reporting_exports"
    )
    from_date = models.DateField()
    to_date = models.DateField()
    report_kind = models.CharField(max_length=32)
    status = models.CharField(max_length=24, default="PENDING")
    generated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "tax_reporting_exports"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(condition=Q(from_date__lte=F("to_date")), name="tax_exp_valid_dates"),
        ]
