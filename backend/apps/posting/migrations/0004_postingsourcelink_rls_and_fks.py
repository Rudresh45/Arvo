# 0004_postingsourcelink_rls_and_fks.py - Adds composite FKs, forced RLS, immutability, and single-source check on posting links.
from django.db import migrations

from common.db.rls_sql import build_tenant_rls_sql

BASE_FORWARD, BASE_REVERSE = build_tenant_rls_sql(
    tables=("posting_source_links",),
    composite_fks=(
        ("posting_source_links", "psl_org_post_fk", "posting_id", "posting_records"),
        ("posting_source_links", "psl_org_grn_fk", "goods_receipt_id", "goods_receipts"),
        ("posting_source_links", "psl_org_del_fk", "delivery_id", "deliveries"),
        ("posting_source_links", "psl_org_inv_fk", "invoice_id", "invoices"),
        ("posting_source_links", "psl_org_sbill_fk", "supplier_bill_id", "supplier_bills"),
        ("posting_source_links", "psl_org_pay_fk", "payment_id", "payments"),
        ("posting_source_links", "psl_org_palloc_fk", "payment_allocation_id", "payment_allocations"),
        ("posting_source_links", "psl_org_oiadj_fk", "open_item_adjustment_id", "open_item_adjustments"),
        ("posting_source_links", "psl_org_cn_fk", "credit_note_id", "credit_notes"),
        ("posting_source_links", "psl_org_pret_fk", "purchase_return_id", "purchase_returns"),
        ("posting_source_links", "psl_org_sret_fk", "sales_return_id", "sales_returns"),
        ("posting_source_links", "psl_org_pdn_fk", "purchase_debit_note_id", "purchase_debit_notes"),
        ("posting_source_links", "psl_org_trf_fk", "transfer_id", "stock_transfers"),
        ("posting_source_links", "psl_org_cnt_fk", "stock_count_id", "stock_counts"),
        ("posting_source_links", "psl_org_adj_fk", "stock_adjustment_id", "stock_adjustments"),
        ("posting_source_links", "psl_org_imp_fk", "import_batch_id", "import_batches"),
    ),
    immutable_tables=("posting_source_links",),
    trigger_fn_name="reject_posting_source_link_mutation",
)

EXTRA_FORWARD = """
ALTER TABLE posting_source_links
    ADD CONSTRAINT pslink_exactly_one_source
    CHECK (num_nonnulls(
        goods_receipt_id,
        delivery_id,
        invoice_id,
        supplier_bill_id,
        payment_id,
        payment_allocation_id,
        open_item_adjustment_id,
        credit_note_id,
        purchase_return_id,
        sales_return_id,
        purchase_debit_note_id,
        transfer_id,
        stock_count_id,
        stock_adjustment_id,
        import_batch_id
    ) = 1);
"""

EXTRA_REVERSE = """
ALTER TABLE posting_source_links DROP CONSTRAINT IF EXISTS pslink_exactly_one_source;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("posting", "0003_postingsourcelink"),
    ]

    operations = [
        migrations.RunSQL(
            sql=BASE_FORWARD + "\n" + EXTRA_FORWARD,
            reverse_sql=EXTRA_REVERSE + "\n" + BASE_REVERSE,
        ),
    ]
