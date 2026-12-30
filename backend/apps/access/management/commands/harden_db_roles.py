# harden_db_roles.py - Applies least-privilege PostgreSQL runtime table and function grants.
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from psycopg import sql

READ_ONLY_GLOBAL_TABLES = (
    "organizations",
    "business_templates",
    "module_registry",
    "permissions",
    "django_content_type",
    "django_migrations",
)
APPEND_ONLY_TABLES = (
    "platform_audit_events",
    "stock_movements",
    "journal_entry_lines",
    "posting_records",
    "posting_source_links",
    "audit_logs",
    "approval_decisions",
    "security_events",
    "payment_allocations",
    "open_item_adjustments",
    "external_tax_attempts",
)
SESSION_TABLES = ("django_session", "django_cache")
EXCLUDED_TABLES = frozenset(
    {
        *READ_ONLY_GLOBAL_TABLES,
        *APPEND_ONLY_TABLES,
        *SESSION_TABLES,
        "django_admin_log",
        "auth_group",
        "auth_group_permissions",
        "auth_permission",
        "auth_user",
        "auth_user_groups",
        "auth_user_user_permissions",
        "users_groups",
        "users_user_permissions",
        "m0_spike_organizations",
    }
)


class Command(BaseCommand):
    help = "Enforce least-privilege PostgreSQL grants on a non-owner runtime role."

    def add_arguments(self, parser: object) -> None:
        parser.add_argument("--runtime-user", default="")

    def handle(self, *args: object, **options: object) -> None:
        role = str(options["runtime_user"]).strip() or str(settings.DATABASES["default"].get("USER", "")).strip()
        if not role:
            raise CommandError("Specify --runtime-user or configure DB_USER.")
        role_id = sql.Identifier(role)
        with connection.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role,))
            if cur.fetchone() is None:
                raise CommandError(f"PostgreSQL role does not exist: {role}")
            cur.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename"
            )
            all_tables = [row[0] for row in cur.fetchall()]
            for table in all_tables:
                cur.execute(
                    sql.SQL("REVOKE ALL ON TABLE {} FROM {}").format(sql.Identifier(table), role_id)
                )
            for table in all_tables:
                if table in READ_ONLY_GLOBAL_TABLES:
                    cur.execute(
                        sql.SQL("GRANT SELECT ON TABLE {} TO {}").format(sql.Identifier(table), role_id)
                    )
                elif table in APPEND_ONLY_TABLES:
                    cur.execute(
                        sql.SQL("GRANT SELECT, INSERT ON TABLE {} TO {}").format(
                            sql.Identifier(table), role_id
                        )
                    )
                elif table in SESSION_TABLES:
                    cur.execute(
                        sql.SQL("GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE {} TO {}").format(
                            sql.Identifier(table), role_id
                        )
                    )
                elif table not in EXCLUDED_TABLES:
                    cur.execute(
                        sql.SQL("GRANT SELECT, INSERT, UPDATE ON TABLE {} TO {}").format(
                            sql.Identifier(table), role_id
                        )
                    )
            cur.execute(
                sql.SQL("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {}").format(role_id)
            )
            cur.execute("REVOKE ALL ON FUNCTION resolve_user_memberships(uuid) FROM PUBLIC")
            cur.execute(
                sql.SQL("GRANT EXECUTE ON FUNCTION resolve_user_memberships(uuid) TO {}").format(role_id)
            )
            cur.execute("SELECT 1 FROM pg_roles WHERE rolname = 'arvo_fn_owner'")
            if cur.fetchone() is not None:
                cur.execute("GRANT USAGE ON SCHEMA public TO arvo_fn_owner")
                cur.execute("GRANT SELECT ON TABLE memberships, organizations TO arvo_fn_owner")
                cur.execute("DROP POLICY IF EXISTS memberships_bootstrap_read ON memberships")
                cur.execute(
                    "CREATE POLICY memberships_bootstrap_read ON memberships "
                    "FOR SELECT TO arvo_fn_owner "
                    "USING (current_setting('app.bootstrap_lookup', true) = 'on')"
                )
                cur.execute("SELECT pg_has_role(current_user, 'arvo_fn_owner', 'SET')")
                if cur.fetchone() == (True,):
                    cur.execute("ALTER FUNCTION resolve_user_memberships(uuid) OWNER TO arvo_fn_owner")
                else:
                    self.stderr.write(
                        "WARNING: GRANT arvo_fn_owner WITH INHERIT FALSE, SET TRUE to current migrator to transfer resolve_user_memberships ownership."
                    )
            else:
                self.stderr.write(
                    "WARNING: arvo_fn_owner role missing; run superuser SQL to create NOLOGIN role arvo_fn_owner."
                )
        self.stdout.write(f"Hardened runtime grants for {role}")
