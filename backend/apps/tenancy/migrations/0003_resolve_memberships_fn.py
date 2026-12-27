# 0003_resolve_memberships_fn.py - Adds bootstrap SQL function resolving user memberships across RLS.
from django.db import migrations

FORWARD_SQL = """
CREATE POLICY memberships_bootstrap_read ON memberships
    FOR SELECT TO CURRENT_USER
    USING (true);

CREATE OR REPLACE FUNCTION resolve_user_memberships(p_user_id uuid)
RETURNS TABLE (
    organization_id uuid,
    organization_slug varchar,
    membership_id uuid,
    status varchar
)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog, public
AS $$
    SELECT m.organization_id, o.slug, m.id, m.status
    FROM memberships m
    JOIN organizations o ON o.id = m.organization_id
    WHERE m.user_id = p_user_id
    ORDER BY o.slug;
$$;

REVOKE ALL ON FUNCTION resolve_user_memberships(uuid) FROM PUBLIC;
"""

REVERSE_SQL = """
DROP FUNCTION IF EXISTS resolve_user_memberships(uuid);
DROP POLICY IF EXISTS memberships_bootstrap_read ON memberships;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("tenancy", "0002_tenancy_rls_and_composite_fks"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
