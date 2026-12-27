# 0004_documentlink_rls_and_fks.py - Adds composite FKs, forced RLS, and single-target check on document links.
from django.db import migrations

from common.db.rls_sql import build_tenant_rls_sql

BASE_FORWARD, BASE_REVERSE = build_tenant_rls_sql(
    tables=("document_links",),
    composite_fks=(
        ("document_links", "dlink_org_doc_fk", "document_id", "documents"),
        ("document_links", "dlink_org_inv_fk", "invoice_id", "invoices"),
        ("document_links", "dlink_org_sbill_fk", "supplier_bill_id", "supplier_bills"),
        ("document_links", "dlink_org_so_fk", "sales_order_id", "sales_orders"),
        ("document_links", "dlink_org_po_fk", "purchase_order_id", "purchase_orders"),
        ("document_links", "dlink_org_del_fk", "delivery_id", "deliveries"),
        ("document_links", "dlink_org_grn_fk", "goods_receipt_id", "goods_receipts"),
        ("document_links", "dlink_org_cust_fk", "customer_id", "customers"),
        ("document_links", "dlink_org_supp_fk", "supplier_id", "suppliers"),
    ),
)

EXTRA_FORWARD = """
ALTER TABLE document_links
    ADD CONSTRAINT dlink_exactly_one_target
    CHECK (num_nonnulls(
        invoice_id,
        supplier_bill_id,
        sales_order_id,
        purchase_order_id,
        delivery_id,
        goods_receipt_id,
        customer_id,
        supplier_id
    ) = 1);
"""

EXTRA_REVERSE = """
ALTER TABLE document_links DROP CONSTRAINT IF EXISTS dlink_exactly_one_target;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("documents", "0003_documentlink"),
    ]

    operations = [
        migrations.RunSQL(
            sql=BASE_FORWARD + "\n" + EXTRA_FORWARD,
            reverse_sql=EXTRA_REVERSE + "\n" + BASE_REVERSE,
        ),
    ]
