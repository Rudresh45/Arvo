# 0002_documents_rls_and_fks.py - Adds composite tenant FKs and forced fail-closed RLS for documents tables.
from django.db import migrations

from common.db.rls_sql import build_tenant_rls_sql

FORWARD_SQL, REVERSE_SQL = build_tenant_rls_sql(
    tables=("documents", "document_versions"),
    composite_fks=(
        ("documents", "docs_org_uploader_fk", "uploaded_by_id", "memberships"),
        ("documents", "docs_org_cur_ver_fk", "current_version_id", "document_versions"),
        ("document_versions", "docv_org_doc_fk", "document_id", "documents"),
        ("document_versions", "docv_org_uploader_fk", "uploaded_by_id", "memberships"),
    ),
)


class Migration(migrations.Migration):
    dependencies = [
        ("documents", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
