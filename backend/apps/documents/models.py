# models.py - Defines private document metadata, immutable versions, and typed record links.
from typing import ClassVar

from django.db import models

from common.db.base_models import TenantScopedModel


class Document(TenantScopedModel):
    title = models.CharField(max_length=240)
    category = models.CharField(max_length=40)
    uploaded_by = models.ForeignKey(
        "tenancy.Membership", on_delete=models.PROTECT, related_name="uploaded_documents"
    )
    visibility = models.CharField(max_length=24, default="PRIVATE")
    status = models.CharField(max_length=24, default="ACTIVE")
    current_version = models.ForeignKey(
        "DocumentVersion",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
    )
    retention_until = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "documents"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="docs_org_id_uniq"),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["organization", "category", "created_at"], name="docs_org_cat_idx"),
        ]


class DocumentVersion(TenantScopedModel):
    document = models.ForeignKey(Document, on_delete=models.PROTECT, related_name="versions")
    version_no = models.PositiveIntegerField()
    object_key = models.CharField(max_length=500, unique=True)
    mime_type = models.CharField(max_length=100)
    size_bytes = models.PositiveBigIntegerField()
    content_hash = models.CharField(max_length=64)
    scan_status = models.CharField(max_length=24, default="QUARANTINED")
    uploaded_by = models.ForeignKey(
        "tenancy.Membership", on_delete=models.PROTECT, related_name="uploaded_document_versions"
    )

    class Meta:
        db_table = "document_versions"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="docv_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "document", "version_no"],
                name="docv_org_doc_ver_uniq",
            ),
        ]


class DocumentLink(TenantScopedModel):
    document = models.ForeignKey(Document, on_delete=models.PROTECT, related_name="links")
    invoice = models.ForeignKey(
        "finance.Invoice",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="document_links",
    )
    supplier_bill = models.ForeignKey(
        "finance.SupplierBill",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="document_links",
    )
    sales_order = models.ForeignKey(
        "sales.SalesOrder",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="document_links",
    )
    purchase_order = models.ForeignKey(
        "procurement.PurchaseOrder",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="document_links",
    )
    delivery = models.ForeignKey(
        "sales.Delivery",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="document_links",
    )
    goods_receipt = models.ForeignKey(
        "procurement.GoodsReceipt",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="document_links",
    )
    customer = models.ForeignKey(
        "masters.Customer",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="document_links",
    )
    supplier = models.ForeignKey(
        "masters.Supplier",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="document_links",
    )

    class Meta:
        db_table = "document_links"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="dlink_org_id_uniq"),
        ]
