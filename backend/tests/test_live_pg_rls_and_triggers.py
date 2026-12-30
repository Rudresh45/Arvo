# test_live_pg_rls_and_triggers.py - Verifies backend RLS, composite FKs, triggers, and checks on live PostgreSQL.
import os
from uuid import uuid4

import psycopg
import pytest
from psycopg import errors

MIGRATOR_DSN = os.environ.get("ARVO_BACKEND_TEST_MIGRATOR_DSN")
RUNTIME_DSN = os.environ.get("ARVO_BACKEND_TEST_RUNTIME_DSN")

pytestmark = pytest.mark.skipif(
    not (MIGRATOR_DSN and RUNTIME_DSN),
    reason="isolated arvo_backend_test DSNs not configured",
)


def _assert_isolated_db(conn: psycopg.Connection[object]) -> None:
    with conn.cursor() as cur:
        cur.execute("SELECT current_database()")
        assert cur.fetchone() == ("arvo_backend_test",)


def test_all_tenant_tables_have_forced_rls_and_policies() -> None:
    with psycopg.connect(MIGRATOR_DSN) as conn:
        _assert_isolated_db(conn)
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity,
                       (SELECT COUNT(*) FROM pg_policies p
                        WHERE p.schemaname = 'public' AND p.tablename = c.relname) AS policy_count
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                JOIN pg_attribute a ON a.attrelid = c.oid
                WHERE n.nspname = 'public'
                  AND c.relkind = 'r'
                  AND c.relname <> 'organizations'
                  AND a.attname = 'organization_id'
                  AND NOT a.attisdropped
                ORDER BY c.relname
                """
            )
            rows = cur.fetchall()
    assert len(rows) >= 100
    missing = [r for r in rows if not (r[1] and r[2] and r[3] >= 1)]
    assert missing == []


def test_runtime_rls_fails_closed_and_blocks_cross_tenant_fk() -> None:
    org_a, org_b = uuid4(), uuid4()
    br_a, br_b = uuid4(), uuid4()
    with psycopg.connect(MIGRATOR_DSN) as conn:
        _assert_isolated_db(conn)
        with conn.transaction(), conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO organizations (id, slug, legal_name, timezone, base_currency, status, version, created_at, updated_at)
                VALUES (%s, %s, 'Org A', 'Asia/Kolkata', 'INR', 'ACTIVE', 1, now(), now()),
                       (%s, %s, 'Org B', 'Asia/Kolkata', 'INR', 'ACTIVE', 1, now(), now())
                """,
                (org_a, f"org-a-{org_a.hex[:8]}", org_b, f"org-b-{org_b.hex[:8]}"),
            )
            cur.execute("SELECT set_config('app.organization_id', %s, true)", (str(org_a),))
            cur.execute(
                """
                INSERT INTO branches (id, organization_id, code, name, address, is_active, version, created_at, updated_at)
                VALUES (%s, %s, 'BR1', 'A Main', '{}'::jsonb, true, 1, now(), now())
                """,
                (br_a, org_a),
            )
            cur.execute("SELECT set_config('app.organization_id', %s, true)", (str(org_b),))
            cur.execute(
                """
                INSERT INTO branches (id, organization_id, code, name, address, is_active, version, created_at, updated_at)
                VALUES (%s, %s, 'BR1', 'B Main', '{}'::jsonb, true, 1, now(), now())
                """,
                (br_b, org_b),
            )

    with psycopg.connect(RUNTIME_DSN) as conn:
        _assert_isolated_db(conn)
        with conn.transaction(), conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM branches WHERE id IN (%s, %s)", (br_a, br_b))
            assert cur.fetchone() == (0,)
            cur.execute("SELECT set_config('app.organization_id', %s, true)", (str(org_a),))
            cur.execute("SELECT id FROM branches WHERE id IN (%s, %s)", (br_a, br_b))
            assert cur.fetchall() == [(br_a,)]
            with pytest.raises(errors.ForeignKeyViolation), conn.transaction():
                cur.execute(
                    """
                    INSERT INTO warehouses (id, organization_id, branch_id, code, name, warehouse_type, address, is_active, version, created_at, updated_at)
                    VALUES (%s, %s, %s, 'WHX', 'Cross Tenant', 'MAIN', '{}'::jsonb, true, 1, now(), now())
                    """,
                    (uuid4(), org_a, br_b),
                )


def test_published_business_template_trigger_blocks_mutation() -> None:
    tpl_id = uuid4()
    with psycopg.connect(MIGRATOR_DSN) as conn:
        _assert_isolated_db(conn)
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO business_templates
                    (id, code, template_version, name, industry, config_schema_version, template_data, status, version, created_at, updated_at)
                VALUES (%s, %s, 1, 'Locked', 'DISTRIBUTION', 1, '{}'::jsonb, 'PUBLISHED', 1, now(), now())
                """,
                (tpl_id, f"tpl-{tpl_id.hex[:8]}"),
            )
            with pytest.raises(errors.RaiseException, match="published_business_template_immutable"), conn.transaction():
                cur.execute("UPDATE business_templates SET name = 'Tampered' WHERE id = %s", (tpl_id,))
            with pytest.raises(errors.RaiseException, match="published_business_template_immutable"), conn.transaction():
                cur.execute("DELETE FROM business_templates WHERE id = %s", (tpl_id,))
        conn.rollback()


def test_single_parent_check_constraints_present() -> None:
    expected = {
        "apreq_exactly_one_parent",
        "oiadj_exactly_one_source",
        "dchg_exactly_one_parent",
        "pslink_exactly_one_source",
        "dlink_exactly_one_target",
        "dtax_exactly_one_line",
    }
    with psycopg.connect(MIGRATOR_DSN) as conn:
        _assert_isolated_db(conn)
        with conn.cursor() as cur:
            cur.execute(
                "SELECT conname FROM pg_constraint WHERE contype = 'c' AND conname = ANY(%s)",
                (list(expected),),
            )
            found = {row[0] for row in cur.fetchall()}
    assert found == expected


def test_platform_audit_immutable_and_bootstrap_policy_scoped() -> None:
    with psycopg.connect(RUNTIME_DSN) as conn:
        _assert_isolated_db(conn)
        with conn.transaction(), conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM memberships")
            assert cur.fetchone() == (0,)
            cur.execute("SELECT set_config('app.bootstrap_lookup', 'on', true)")
            cur.execute("SELECT COUNT(*) FROM memberships")
            assert cur.fetchone() == (0,)
    with psycopg.connect(MIGRATOR_DSN) as conn:
        _assert_isolated_db(conn)
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT r.rolcanlogin, r.rolsuper, r.rolbypassrls, p.prosecdef
                FROM pg_proc p
                JOIN pg_roles r ON r.oid = p.proowner
                WHERE p.proname = 'resolve_user_memberships'
                """
            )
            proc_info = cur.fetchone()
            assert proc_info is not None and proc_info[3] is True
            cur.execute("SELECT 1 FROM pg_roles WHERE rolname = 'arvo_fn_owner'")
            if cur.fetchone() == (1,):
                assert proc_info[:3] == (False, False, False)
            event_id = uuid4()
            cur.execute(
                """
                INSERT INTO platform_audit_events (id, action, reason, sanitized_metadata, version, created_at, updated_at, occurred_at, correlation_id)
                VALUES (%s, 'test.event', '', '{}'::jsonb, 1, now(), now(), now(), %s)
                """,
                (event_id, uuid4()),
            )
            with pytest.raises(errors.RaiseException, match="immutable_platform_audit_event"), conn.transaction():
                cur.execute("DELETE FROM platform_audit_events WHERE id = %s", (event_id,))
        conn.rollback()
