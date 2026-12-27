# 0004_documenttaxcomponent_rls_and_fks.py - Adds composite FKs, forced RLS, and single-line check on tax components.
from django.db import migrations

from common.db.rls_sql import build_tenant_rls_sql

BASE_FORWARD, BASE_REVERSE = build_tenant_rls_sql(
    tables=("document_tax_components",),
    composite_fks=(
        ("document_tax_components", "dtax_org_invi_fk", "invoice_item_id", "invoice_items"),
        ("document_tax_components", "dtax_org_sbilli_fk", "supplier_bill_item_id", "supplier_bill_items"),
        ("document_tax_components", "dtax_org_cni_fk", "credit_note_item_id", "credit_note_items"),
        ("document_tax_components", "dtax_org_pdni_fk", "debit_note_item_id", "purchase_debit_note_items"),
        ("document_tax_components", "dtax_org_trate_fk", "tax_rate_id", "tax_rates"),
    ),
)

EXTRA_FORWARD = """
ALTER TABLE document_tax_components
    ADD CONSTRAINT dtax_exactly_one_line
    CHECK (num_nonnulls(
        invoice_item_id,
        supplier_bill_item_id,
        credit_note_item_id,
        debit_note_item_id
    ) = 1);
"""

EXTRA_REVERSE = """
ALTER TABLE document_tax_components DROP CONSTRAINT IF EXISTS dtax_exactly_one_line;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("taxation", "0003_documenttaxcomponent"),
    ]

    operations = [
        migrations.RunSQL(
            sql=BASE_FORWARD + "\n" + EXTRA_FORWARD,
            reverse_sql=EXTRA_REVERSE + "\n" + BASE_REVERSE,
        ),
    ]
