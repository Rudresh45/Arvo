# 0002_taxation_rls_and_fks.py - Adds composite FKs, forced RLS, and tax attempt immutability trigger.
from django.db import migrations

from common.db.rls_sql import build_tenant_rls_sql

FORWARD_SQL, REVERSE_SQL = build_tenant_rls_sql(
    tables=(
        "tax_registrations",
        "tax_codes",
        "tax_rates",
        "document_sequences",
        "external_tax_documents",
        "external_tax_attempts",
        "tax_reporting_exports",
    ),
    composite_fks=(
        ("tax_registrations", "treg_org_br_fk", "branch_id", "branches"),
        ("tax_rates", "trate_org_code_fk", "tax_code_id", "tax_codes"),
        ("document_sequences", "dseq_org_treg_fk", "tax_profile_id", "tax_registrations"),
        ("document_sequences", "dseq_org_br_fk", "branch_id", "branches"),
        ("document_sequences", "dseq_org_fy_fk", "fiscal_year_id", "fiscal_years"),
        ("external_tax_documents", "etax_org_treg_fk", "tax_registration_id", "tax_registrations"),
        ("external_tax_attempts", "etaxa_org_doc_fk", "external_document_id", "external_tax_documents"),
        ("tax_reporting_exports", "texp_org_treg_fk", "tax_registration_id", "tax_registrations"),
    ),
    immutable_tables=("external_tax_attempts",),
    trigger_fn_name="reject_tax_attempt_mutation",
)


class Migration(migrations.Migration):
    dependencies = [
        ("taxation", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
