# 0002_posting_rls_and_fks.py - Adds composite FKs, forced RLS, and posting record immutability trigger.
from django.db import migrations

from common.db.rls_sql import build_tenant_rls_sql

FORWARD_SQL, REVERSE_SQL = build_tenant_rls_sql(
    tables=(
        "idempotency_keys",
        "posting_records",
        "outbox_events",
        "inbox_events",
        "durable_jobs",
    ),
    composite_fks=(
        ("idempotency_keys", "idem_org_actor_fk", "actor_membership_id", "memberships"),
        ("posting_records", "post_org_idem_fk", "idempotency_id", "idempotency_keys"),
        ("posting_records", "post_org_actor_fk", "actor_membership_id", "memberships"),
        ("posting_records", "post_org_rev_fk", "reverses_posting_id", "posting_records"),
        ("inbox_events", "inbox_org_event_fk", "event_id", "outbox_events"),
    ),
    immutable_tables=("posting_records",),
    trigger_fn_name="reject_posting_record_mutation",
)


class Migration(migrations.Migration):
    dependencies = [
        ("posting", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
