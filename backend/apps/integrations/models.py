# models.py - Defines staged import mappings, import rows, and authorized export jobs.
from typing import ClassVar

from django.db import models

from common.db.base_models import TenantScopedModel


class ImportMapping(TenantScopedModel):
    code = models.CharField(max_length=50)
    entity_type = models.CharField(max_length=40)
    mapping_version = models.PositiveIntegerField()
    mapping = models.JSONField(default=dict)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "import_mappings"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="imap_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "code", "mapping_version"],
                name="imap_org_code_ver_uniq",
            ),
        ]


class ImportRow(TenantScopedModel):
    batch = models.ForeignKey(
        "masters.ImportBatch",
        on_delete=models.PROTECT,
        related_name="rows",
    )
    row_no = models.PositiveIntegerField()
    normalized_data = models.JSONField(default=dict)
    validation_errors = models.JSONField(default=list)
    status = models.CharField(max_length=24, default="PENDING")
    target_reference = models.UUIDField(null=True, blank=True)

    class Meta:
        db_table = "import_rows"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="irow_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "batch", "row_no"],
                name="irow_org_batch_row_uniq",
            ),
        ]


class ExportJob(TenantScopedModel):
    requested_by = models.ForeignKey(
        "tenancy.Membership",
        on_delete=models.PROTECT,
        related_name="export_jobs",
    )
    report_kind = models.CharField(max_length=40)
    filters = models.JSONField(default=dict)
    status = models.CharField(max_length=24, default="PENDING")
    result_document = models.ForeignKey(
        "documents.Document",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="export_jobs",
    )
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "export_jobs"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="expj_org_id_uniq"),
        ]
