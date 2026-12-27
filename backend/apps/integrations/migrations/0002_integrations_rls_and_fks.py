# 0002_integrations_rls_and_fks.py - Adds composite tenant FKs and forced fail-closed RLS for integrations tables.
from django.db import migrations

from common.db.rls_sql import build_tenant_rls_sql

FORWARD_SQL, REVERSE_SQL = build_tenant_rls_sql(
    tables=("import_mappings", "import_rows", "export_jobs"),
    composite_fks=(
        ("import_rows", "irow_org_batch_fk", "batch_id", "import_batches"),
        ("export_jobs", "expj_org_req_by_fk", "requested_by_id", "memberships"),
        ("export_jobs", "expj_org_res_doc_fk", "result_document_id", "documents"),
    ),
)


class Migration(migrations.Migration):
    dependencies = [
        ("integrations", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
