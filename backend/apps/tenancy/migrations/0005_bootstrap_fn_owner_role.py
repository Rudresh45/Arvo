# 0005_bootstrap_fn_owner_role.py - Binds resolve_user_memberships and its bootstrap policy to NOLOGIN role arvo_fn_owner.
from django.db import migrations

FORWARD_SQL = """
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'arvo_fn_owner') THEN
        IF EXISTS (
            SELECT 1 FROM pg_roles
            WHERE rolname = current_user AND (rolsuper OR rolcreaterole)
        ) THEN
            CREATE ROLE arvo_fn_owner NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
        END IF;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'arvo_fn_owner') THEN
        IF EXISTS (
            SELECT 1 FROM pg_roles
            WHERE rolname = current_user AND (rolsuper OR rolcreaterole)
        ) AND NOT pg_has_role(current_user, 'arvo_fn_owner', 'SET') THEN
            EXECUTE format('GRANT arvo_fn_owner TO %I WITH INHERIT FALSE, SET TRUE', current_user);
        END IF;
        GRANT USAGE ON SCHEMA public TO arvo_fn_owner;
        GRANT SELECT ON TABLE memberships, organizations TO arvo_fn_owner;
        DROP POLICY IF EXISTS memberships_bootstrap_read ON memberships;
        CREATE POLICY memberships_bootstrap_read ON memberships
            FOR SELECT TO arvo_fn_owner
            USING (current_setting('app.bootstrap_lookup', true) = 'on');
        IF pg_has_role(current_user, 'arvo_fn_owner', 'SET') THEN
            ALTER FUNCTION resolve_user_memberships(uuid) OWNER TO arvo_fn_owner;
        END IF;
    END IF;
END
$$;
"""

REVERSE_SQL = """
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'arvo_fn_owner')
       AND pg_has_role(current_user, 'arvo_fn_owner', 'SET') THEN
        EXECUTE format('ALTER FUNCTION resolve_user_memberships(uuid) OWNER TO %I', current_user);
    END IF;
    DROP POLICY IF EXISTS memberships_bootstrap_read ON memberships;
    CREATE POLICY memberships_bootstrap_read ON memberships
        FOR SELECT TO CURRENT_USER
        USING (current_setting('app.bootstrap_lookup', true) = 'on');
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'arvo_fn_owner') THEN
        REVOKE ALL ON TABLE memberships, organizations FROM arvo_fn_owner;
    END IF;
END
$$;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("tenancy", "0004_harden_bootstrap_fn_and_grants"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
