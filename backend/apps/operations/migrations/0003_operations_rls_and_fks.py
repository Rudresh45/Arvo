# 0003_operations_rls_and_fks.py - Adds composite FKs, forced RLS, and security event immutability trigger.
from django.db import migrations

from common.db.rls_sql import build_tenant_rls_sql

FORWARD_SQL, REVERSE_SQL = build_tenant_rls_sql(
    tables=(
        "security_events",
        "notifications",
        "notification_preferences",
        "reconciliation_runs",
    ),
    composite_fks=(
        ("notifications", "notif_org_recip_fk", "recipient_id", "memberships"),
        ("notifications", "notif_org_event_fk", "event_id", "outbox_events"),
        ("notification_preferences", "notifp_org_mem_fk", "membership_id", "memberships"),
    ),
    immutable_tables=("security_events",),
    trigger_fn_name="reject_security_event_mutation",
)


class Migration(migrations.Migration):
    dependencies = [
        ("operations", "0002_initial"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
