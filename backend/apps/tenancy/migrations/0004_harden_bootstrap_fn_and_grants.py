# 0004_harden_bootstrap_fn_and_grants.py - Restricts memberships bootstrap RLS policy to resolve_user_memberships function execution.
from django.db import migrations

FORWARD_SQL = """
DROP POLICY IF EXISTS memberships_bootstrap_read ON memberships;
CREATE POLICY memberships_bootstrap_read ON memberships
    FOR SELECT TO CURRENT_USER
    USING (current_setting('app.bootstrap_lookup', true) = 'on');

CREATE OR REPLACE FUNCTION resolve_user_memberships(p_user_id uuid)
RETURNS TABLE (
    organization_id uuid,
    organization_slug varchar,
    membership_id uuid,
    status varchar
)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public
AS $$
BEGIN
    PERFORM set_config('app.bootstrap_lookup', 'on', true);
    RETURN QUERY
    SELECT m.organization_id, o.slug, m.id, m.status
    FROM memberships m
    JOIN organizations o ON o.id = m.organization_id
    WHERE m.user_id = p_user_id
    ORDER BY o.slug;
    PERFORM set_config('app.bootstrap_lookup', '', true);
END;
$$;

REVOKE ALL ON FUNCTION resolve_user_memberships(uuid) FROM PUBLIC;
"""

REVERSE_SQL = """
DROP POLICY IF EXISTS memberships_bootstrap_read ON memberships;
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


class Migration(migrations.Migration):
    dependencies = [
        ("tenancy", "0003_resolve_memberships_fn"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
