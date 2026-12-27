# models.py - Defines idempotency keys, immutable posting records, outbox, inbox, and durable jobs.
from typing import ClassVar
from uuid import uuid4

from django.db import models
from django.db.models import Q
from django.utils import timezone

from common.db.base_models import TenantScopedModel


class IdempotencyState(models.TextChoices):
    STARTED = "STARTED", "Started"
    COMPLETED = "COMPLETED", "Completed"
    FAILED = "FAILED", "Failed"


class OutboxStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    PUBLISHED = "PUBLISHED", "Published"
    FAILED = "FAILED", "Failed"


class DurableJobStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    LEASED = "LEASED", "Leased"
    DONE = "DONE", "Done"
    FAILED = "FAILED", "Failed"


class IdempotencyKey(TenantScopedModel):
    operation = models.CharField(max_length=100)
    key = models.CharField(max_length=150)
    actor_membership = models.ForeignKey(
        "tenancy.Membership",
        on_delete=models.PROTECT,
        related_name="idempotency_keys",
    )
    request_hash = models.CharField(max_length=64)
    response_status = models.PositiveSmallIntegerField(null=True, blank=True)
    response_reference = models.UUIDField(null=True, blank=True)
    result = models.JSONField(null=True, blank=True)
    state = models.CharField(
        max_length=24,
        choices=IdempotencyState.choices,
        default=IdempotencyState.STARTED,
    )
    completed_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "idempotency_keys"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="idem_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "operation", "actor_membership", "key"],
                name="idem_org_op_actor_key_uniq",
            ),
        ]


class PostingRecord(TenantScopedModel):
    operation = models.CharField(max_length=80)
    idempotency = models.ForeignKey(
        IdempotencyKey,
        on_delete=models.PROTECT,
        related_name="posting_records",
    )
    posting_date = models.DateField()
    posted_at = models.DateTimeField(default=timezone.now)
    actor_membership = models.ForeignKey(
        "tenancy.Membership",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="posting_records",
    )
    correlation_id = models.UUIDField(default=uuid4)
    reverses_posting = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="reversals",
    )

    class Meta:
        db_table = "posting_records"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="post_rec_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "idempotency"],
                name="post_rec_org_idem_uniq",
            ),
            models.UniqueConstraint(
                fields=["organization", "reverses_posting"],
                condition=Q(reverses_posting__isnull=False),
                name="post_rec_one_reversal_uniq",
            ),
        ]


class OutboxEvent(TenantScopedModel):
    event_type = models.CharField(max_length=100)
    schema_version = models.PositiveIntegerField(default=1)
    aggregate_type = models.CharField(max_length=50)
    aggregate_id = models.UUIDField()
    occurred_at = models.DateTimeField(default=timezone.now)
    correlation_id = models.UUIDField(default=uuid4)
    payload = models.JSONField(default=dict)
    status = models.CharField(
        max_length=24,
        choices=OutboxStatus.choices,
        default=OutboxStatus.PENDING,
    )
    attempts = models.PositiveIntegerField(default=0)
    next_attempt_at = models.DateTimeField(null=True, blank=True)
    lease_until = models.DateTimeField(null=True, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "outbox_events"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="outbox_org_id_uniq"),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["status", "next_attempt_at"],
                condition=Q(status=OutboxStatus.PENDING),
                name="outbox_pending_poll_idx",
            ),
        ]


class InboxEvent(TenantScopedModel):
    consumer_code = models.CharField(max_length=80)
    event = models.ForeignKey(OutboxEvent, on_delete=models.PROTECT, related_name="inbox_receipts")
    processed_at = models.DateTimeField(default=timezone.now)
    result_hash = models.CharField(max_length=64, default="", blank=True)

    class Meta:
        db_table = "inbox_events"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["organization", "consumer_code", "event"],
                name="inbox_org_consumer_event_uniq",
            ),
        ]


class DurableJob(TenantScopedModel):
    job_type = models.CharField(max_length=80)
    dedupe_key = models.CharField(max_length=160, null=True, blank=True)
    payload = models.JSONField(default=dict)
    status = models.CharField(
        max_length=24,
        choices=DurableJobStatus.choices,
        default=DurableJobStatus.PENDING,
    )
    attempts = models.PositiveIntegerField(default=0)
    max_attempts = models.PositiveIntegerField(default=5)
    next_run_at = models.DateTimeField(default=timezone.now)
    lease_until = models.DateTimeField(null=True, blank=True)
    lease_owner = models.CharField(max_length=80, null=True, blank=True)
    last_error_code = models.CharField(max_length=80, default="", blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "durable_jobs"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="djob_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "job_type", "dedupe_key"],
                condition=Q(dedupe_key__isnull=False),
                name="djob_org_type_dedupe_uniq",
            ),
            models.CheckConstraint(
                condition=~Q(status=DurableJobStatus.LEASED) | Q(lease_until__isnull=False),
                name="djob_leased_has_until",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["next_run_at", "id"],
                condition=Q(status=DurableJobStatus.PENDING),
                name="djob_pending_poll_idx",
            ),
        ]


class PostingSourceLink(TenantScopedModel):
    posting = models.ForeignKey(PostingRecord, on_delete=models.PROTECT, related_name="source_links")
    goods_receipt = models.ForeignKey(
        "procurement.GoodsReceipt",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="posting_source_links",
    )
    delivery = models.ForeignKey(
        "sales.Delivery",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="posting_source_links",
    )
    invoice = models.ForeignKey(
        "finance.Invoice",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="posting_source_links",
    )
    supplier_bill = models.ForeignKey(
        "finance.SupplierBill",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="posting_source_links",
    )
    payment = models.ForeignKey(
        "finance.Payment",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="posting_source_links",
    )
    payment_allocation = models.ForeignKey(
        "finance.PaymentAllocation",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="posting_source_links",
    )
    open_item_adjustment = models.ForeignKey(
        "finance.OpenItemAdjustment",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="posting_source_links",
    )
    credit_note = models.ForeignKey(
        "finance.CreditNote",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="posting_source_links",
    )
    purchase_return = models.ForeignKey(
        "procurement.PurchaseReturn",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="posting_source_links",
    )
    sales_return = models.ForeignKey(
        "sales.SalesReturn",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="posting_source_links",
    )
    purchase_debit_note = models.ForeignKey(
        "finance.PurchaseDebitNote",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="posting_source_links",
    )
    transfer = models.ForeignKey(
        "inventory.StockTransfer",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="posting_source_links",
    )
    stock_count = models.ForeignKey(
        "inventory.StockCount",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="posting_source_links",
    )
    stock_adjustment = models.ForeignKey(
        "inventory.StockAdjustment",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="posting_source_links",
    )
    import_batch = models.ForeignKey(
        "masters.ImportBatch",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="posting_source_links",
    )
    source_action = models.CharField(max_length=32)

    class Meta:
        db_table = "posting_source_links"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="pslink_org_id_uniq"),
        ]
