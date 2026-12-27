# test_rls_pg.py - Validates PostgreSQL RLS, composite FKs, bootstrap, and dispatcher roles.
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from uuid import uuid4

import psycopg
import pytest
from psycopg import errors

MIGRATOR_DSN = os.environ.get("ARVO_SPIKE_MIGRATOR_DSN")
RUNTIME_DSN = os.environ.get("ARVO_SPIKE_RUNTIME_DSN")
BOOTSTRAP_DSN = os.environ.get("ARVO_SPIKE_BOOTSTRAP_DSN")
DISPATCHER_DSN = os.environ.get("ARVO_SPIKE_DISPATCHER_DSN")
SQL_FILE = Path(__file__).resolve().parent.parent / "sql" / "01_rls_schema.sql"

pytestmark = pytest.mark.skipif(
    not all([MIGRATOR_DSN, RUNTIME_DSN, BOOTSTRAP_DSN, DISPATCHER_DSN]),
    reason="isolated arvo_m0_spike DSNs not configured",
)


@pytest.fixture()
def rls_data() -> dict[str, object]:
    with psycopg.connect(MIGRATOR_DSN) as conn, conn.transaction(), conn.cursor() as cur:
        cur.execute("SELECT current_database()")
        assert cur.fetchone()[0] == "arvo_m0_spike"
        cur.execute("DROP SCHEMA IF EXISTS spike_rls CASCADE")
        cur.execute(SQL_FILE.read_text(encoding="utf-8"))
        org_a, org_b = uuid4(), uuid4()
        user_a, user_b = uuid4(), uuid4()
        br_a, br_b = uuid4(), uuid4()
        wh_a, wh_b = uuid4(), uuid4()
        job_a, job_b = uuid4(), uuid4()
        cur.execute(
            "INSERT INTO spike_rls.organizations (id, slug) VALUES (%s, %s), (%s, %s)",
            (org_a, "tenant-a", org_b, "tenant-b"),
        )
        cur.execute(
            "INSERT INTO spike_rls.users (id, email) VALUES (%s, %s), (%s, %s)",
            (user_a, "a@example.invalid", user_b, "b@example.invalid"),
        )
        cur.execute(
            """
            INSERT INTO spike_rls.memberships (id, organization_id, user_id, status)
            VALUES (%s, %s, %s, 'ACTIVE'), (%s, %s, %s, 'ACTIVE')
            """,
            (uuid4(), org_a, user_a, uuid4(), org_b, user_b),
        )
        cur.execute(
            """
            INSERT INTO spike_rls.branches (id, organization_id, code, name)
            VALUES (%s, %s, 'BR1', 'A-Main'), (%s, %s, 'BR1', 'B-Main')
            """,
            (br_a, org_a, br_b, org_b),
        )
        cur.execute(
            """
            INSERT INTO spike_rls.warehouses (id, organization_id, branch_id, code)
            VALUES (%s, %s, %s, 'WH1'), (%s, %s, %s, 'WH1')
            """,
            (wh_a, org_a, br_a, wh_b, org_b, br_b),
        )
        cur.execute(
            """
            INSERT INTO spike_rls.durable_jobs
                (id, organization_id, job_type, status, next_run_at)
            VALUES
                (%s, %s, 'email.send', 'PENDING', now() - interval '1 minute'),
                (%s, %s, 'email.send', 'PENDING', now() - interval '1 minute')
            """,
            (job_a, org_a, job_b, org_b),
        )
        return {
            "org_a": org_a,
            "org_b": org_b,
            "user_a": user_a,
            "br_a": br_a,
            "br_b": br_b,
            "wh_a": wh_a,
            "wh_b": wh_b,
            "job_a": job_a,
            "job_b": job_b,
        }


def test_spike_roles_are_unprivileged_and_non_owners(rls_data: dict[str, object]) -> None:
    with psycopg.connect(MIGRATOR_DSN) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT rolname, rolsuper, rolbypassrls, rolcanlogin
            FROM pg_roles
            WHERE rolname IN (
                'arvo_spike_runtime',
                'arvo_spike_bootstrap',
                'arvo_spike_dispatcher',
                'arvo_spike_fn_owner'
            )
            ORDER BY rolname
            """
        )
        rows = cur.fetchall()
        assert len(rows) == 4
        assert all(not rolsuper and not rolbypassrls for _, rolsuper, rolbypassrls, _ in rows)
        fn_owner_row = next(r for r in rows if r[0] == "arvo_spike_fn_owner")
        assert fn_owner_row[3] is False

        cur.execute(
            """
            SELECT proname, pg_get_userbyid(proowner), prosecdef
            FROM pg_proc p
            JOIN pg_namespace n ON n.oid = p.pronamespace
            WHERE n.nspname = 'spike_rls'
              AND p.proname IN ('resolve_user_memberships', 'claim_due_jobs')
            ORDER BY proname
            """
        )
        proc_rows = cur.fetchall()
        assert proc_rows == [
            ("claim_due_jobs", "arvo_spike_fn_owner", True),
            ("resolve_user_memberships", "arvo_spike_fn_owner", True),
        ]

        cur.execute(
            """
            SELECT COUNT(*)
            FROM pg_tables
            WHERE schemaname = 'spike_rls'
              AND tableowner IN (
                  'arvo_spike_runtime',
                  'arvo_spike_bootstrap',
                  'arvo_spike_dispatcher',
                  'arvo_spike_fn_owner'
              )
            """
        )
        assert cur.fetchone()[0] == 0

        for table in ("branches", "warehouses"):
            cur.execute(
                "SELECT has_table_privilege('arvo_spike_fn_owner', %s, 'SELECT')",
                (f"spike_rls.{table}",),
            )
            assert cur.fetchone()[0] is False

        cur.execute(
            "SELECT has_schema_privilege('arvo_spike_fn_owner', 'spike_rls', 'CREATE')"
        )
        assert cur.fetchone()[0] is False


def test_runtime_role_fails_closed_without_or_empty_context(rls_data: dict[str, object]) -> None:
    with psycopg.connect(RUNTIME_DSN) as conn, conn.cursor() as cur:
        for table in ("memberships", "branches", "warehouses", "durable_jobs"):
            cur.execute(f"SELECT COUNT(*) FROM spike_rls.{table}")
            assert cur.fetchone()[0] == 0
        conn.rollback()
        with pytest.raises(errors.InsufficientPrivilege):
            cur.execute(
                "INSERT INTO spike_rls.branches (id, organization_id, code, name) VALUES (%s, %s, 'X', 'X')",
                (uuid4(), rls_data["org_a"]),
            )
        conn.rollback()
        with pytest.raises(errors.InsufficientPrivilege):
            cur.execute(
                "INSERT INTO spike_rls.memberships (id, organization_id, user_id, status) VALUES (%s, %s, %s, 'ACTIVE')",
                (uuid4(), rls_data["org_a"], uuid4()),
            )
        conn.rollback()
        with pytest.raises(errors.InsufficientPrivilege):
            cur.execute(
                "INSERT INTO spike_rls.warehouses (id, organization_id, branch_id, code) VALUES (%s, %s, %s, 'WX')",
                (uuid4(), rls_data["org_a"], rls_data["br_a"]),
            )
        conn.rollback()
        with pytest.raises(errors.InsufficientPrivilege):
            cur.execute(
                """
                INSERT INTO spike_rls.durable_jobs (id, organization_id, job_type, status, next_run_at)
                VALUES (%s, %s, 'email.send', 'PENDING', now())
                """,
                (uuid4(), rls_data["org_a"]),
            )
        conn.rollback()
        with conn.transaction():
            cur.execute("SELECT set_config('app.organization_id', '', true)")
            for table in ("memberships", "branches", "warehouses", "durable_jobs"):
                cur.execute(f"SELECT COUNT(*) FROM spike_rls.{table}")
                assert cur.fetchone()[0] == 0


class _ForceRollback(Exception):
    pass


def test_tenant_isolation_with_check_and_context_reset(rls_data: dict[str, object]) -> None:
    with psycopg.connect(RUNTIME_DSN) as conn:
        with conn.transaction(), conn.cursor() as cur:
            cur.execute(
                "SELECT set_config('app.organization_id', %s, true)",
                (str(rls_data["org_a"]),),
            )
            cur.execute("SELECT id FROM spike_rls.branches")
            assert [r[0] for r in cur.fetchall()] == [rls_data["br_a"]]
            cur.execute("SELECT id FROM spike_rls.branches WHERE id = %s", (rls_data["br_b"],))
            assert cur.fetchall() == []
        with pytest.raises(errors.InsufficientPrivilege), conn.transaction(), conn.cursor() as cur:
            cur.execute(
                "SELECT set_config('app.organization_id', %s, true)",
                (str(rls_data["org_a"]),),
            )
            cur.execute(
                "INSERT INTO spike_rls.branches (id, organization_id, code, name) VALUES (%s, %s, 'X', 'X')",
                (uuid4(), rls_data["org_b"]),
            )
        with pytest.raises(errors.InsufficientPrivilege), conn.transaction(), conn.cursor() as cur:
            cur.execute(
                "SELECT set_config('app.organization_id', %s, true)",
                (str(rls_data["org_a"]),),
            )
            cur.execute(
                "UPDATE spike_rls.branches SET organization_id = %s WHERE id = %s",
                (rls_data["org_b"], rls_data["br_a"]),
            )
        with pytest.raises(errors.ForeignKeyViolation), conn.transaction(), conn.cursor() as cur:
            cur.execute(
                "SELECT set_config('app.organization_id', %s, true)",
                (str(rls_data["org_a"]),),
            )
            cur.execute(
                """
                INSERT INTO spike_rls.warehouses (id, organization_id, branch_id, code)
                VALUES (%s, %s, %s, 'WH-CROSS')
                """,
                (uuid4(), rls_data["org_a"], rls_data["br_b"]),
            )
        with conn.transaction(), conn.cursor() as cur:
            cur.execute("SELECT nullif(current_setting('app.organization_id', true), '')")
            assert cur.fetchone()[0] is None
            cur.execute("SELECT COUNT(*) FROM spike_rls.branches")
            assert cur.fetchone()[0] == 0

        with pytest.raises(_ForceRollback), conn.transaction(), conn.cursor() as cur:
            cur.execute(
                "SELECT set_config('app.organization_id', %s, true)",
                (str(rls_data["org_a"]),),
            )
            cur.execute("SELECT nullif(current_setting('app.organization_id', true), '')")
            assert cur.fetchone()[0] == str(rls_data["org_a"])
            raise _ForceRollback()
        with conn.transaction(), conn.cursor() as cur:
            cur.execute("SELECT nullif(current_setting('app.organization_id', true), '')")
            assert cur.fetchone()[0] is None
            cur.execute("SELECT COUNT(*) FROM spike_rls.branches")
            assert cur.fetchone()[0] == 0


def test_cross_role_function_execute_denied(rls_data: dict[str, object]) -> None:
    with psycopg.connect(RUNTIME_DSN) as conn, conn.cursor() as cur:
        with pytest.raises(errors.InsufficientPrivilege):
            cur.execute("SELECT * FROM spike_rls.resolve_user_memberships(%s)", (rls_data["user_a"],))
        conn.rollback()
        with pytest.raises(errors.InsufficientPrivilege):
            cur.execute("SELECT * FROM spike_rls.claim_due_jobs(1, 'rt-worker', 60)")
        conn.rollback()

    with psycopg.connect(BOOTSTRAP_DSN) as conn, conn.cursor() as cur:
        with pytest.raises(errors.InsufficientPrivilege):
            cur.execute("SELECT * FROM spike_rls.claim_due_jobs(1, 'bs-worker', 60)")
        conn.rollback()

    with psycopg.connect(DISPATCHER_DSN) as conn, conn.cursor() as cur:
        with pytest.raises(errors.InsufficientPrivilege):
            cur.execute("SELECT * FROM spike_rls.resolve_user_memberships(%s)", (rls_data["user_a"],))
        conn.rollback()


def test_bootstrap_role_only_resolves_target_user_memberships(rls_data: dict[str, object]) -> None:
    with psycopg.connect(BOOTSTRAP_DSN) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT organization_id FROM spike_rls.resolve_user_memberships(%s)",
            (rls_data["user_a"],),
        )
        assert [r[0] for r in cur.fetchall()] == [rls_data["org_a"]]
        with pytest.raises(errors.InsufficientPrivilege):
            cur.execute("SELECT * FROM spike_rls.branches")
        conn.rollback()
        with pytest.raises(errors.InsufficientPrivilege):
            cur.execute("SELECT * FROM spike_rls.memberships")
        conn.rollback()


def test_dispatcher_validation_expired_lease_and_skip_locked(rls_data: dict[str, object]) -> None:
    with psycopg.connect(DISPATCHER_DSN) as conn, conn.cursor() as cur:
        for bad_args in (
            (None, "worker-1", 60),
            (0, "worker-1", 60),
            (-1, "worker-1", 60),
            (1, "   ", 60),
            (1, "", 60),
            (1, "\t\n", 60),
            (1, "w" * 81, 60),
            (1, None, 60),
            (1, "worker-1", 0),
            (1, "worker-1", -5),
            (1, "worker-1", 3601),
            (1, "worker-1", None),
        ):
            with pytest.raises(errors.RaiseException):
                cur.execute("SELECT * FROM spike_rls.claim_due_jobs(%s, %s, %s)", bad_args)
            conn.rollback()

    barrier = Barrier(2)

    def claim(worker: str) -> list[tuple[object, object, object]]:
        with psycopg.connect(DISPATCHER_DSN) as conn, conn.transaction(), conn.cursor() as cur:
            barrier.wait(timeout=5)
            cur.execute(
                "SELECT job_id, organization_id, job_type FROM spike_rls.claim_due_jobs(1, %s, 60)",
                (worker,),
            )
            return cur.fetchall()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(claim, ["worker-1", "worker-2"]))
    claimed = [row[0] for batch in results for row in batch]
    assert len(claimed) == 2
    assert set(claimed) == {rls_data["job_a"], rls_data["job_b"]}

    with psycopg.connect(MIGRATOR_DSN) as conn, conn.transaction(), conn.cursor() as cur:
        cur.execute(
            """
            UPDATE spike_rls.durable_jobs
            SET lease_until = now() - interval '5 seconds'
            WHERE id = %s
            """,
            (rls_data["job_a"],),
        )

    with psycopg.connect(DISPATCHER_DSN) as conn, conn.transaction(), conn.cursor() as cur:
        cur.execute(
            "SELECT job_id FROM spike_rls.claim_due_jobs(150, 'worker-reclaim', 60)"
        )
        assert [r[0] for r in cur.fetchall()] == [rls_data["job_a"]]

    with psycopg.connect(MIGRATOR_DSN) as conn, conn.transaction(), conn.cursor() as cur:
        cur.execute("SELECT lease_owner FROM spike_rls.durable_jobs WHERE id = %s", (rls_data["job_a"],))
        assert cur.fetchone()[0] == "worker-reclaim"

    with psycopg.connect(DISPATCHER_DSN) as conn, conn.cursor() as cur:
        with pytest.raises(errors.InsufficientPrivilege):
            cur.execute("SELECT * FROM spike_rls.durable_jobs")
        conn.rollback()
