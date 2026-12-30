# 0004_platform_audit_immutable.py - Prevents mutation or deletion of global platform audit events.
from django.db import migrations

FORWARD_SQL = """
CREATE OR REPLACE FUNCTION reject_platform_audit_mutation()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog
AS $$
BEGIN
    RAISE EXCEPTION 'immutable_platform_audit_event';
END;
$$;

CREATE TRIGGER platform_audit_events_immutable
    BEFORE UPDATE OR DELETE ON platform_audit_events
    FOR EACH ROW EXECUTE FUNCTION reject_platform_audit_mutation();
"""

REVERSE_SQL = """
DROP TRIGGER IF EXISTS platform_audit_events_immutable ON platform_audit_events;
DROP FUNCTION IF EXISTS reject_platform_audit_mutation();
"""


class Migration(migrations.Migration):
    dependencies = [
        ("operations", "0003_operations_rls_and_fks"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
