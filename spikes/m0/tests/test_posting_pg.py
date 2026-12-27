# test_posting_pg.py - Validates locking, idempotency, rollback, triggers, and reversals on PostgreSQL.
import os
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from threading import Barrier
from uuid import uuid4

import psycopg
import pytest
from psycopg import errors

from posting_spike import (
    AlreadyReversedError,
    ClosedPeriodError,
    IdempotencyConflictError,
    InsufficientStockError,
    NotFoundError,
    ReceiptCommand,
    SimulatedFaultError,
    close_period,
    post_receipt,
    reserve_stock,
    reverse_receipt,
    set_tenant_context,
)

MIGRATOR_DSN = os.environ.get("ARVO_SPIKE_MIGRATOR_DSN")
RUNTIME_DSN = os.environ.get("ARVO_SPIKE_RUNTIME_DSN")
SQL_FILE = Path(__file__).resolve().parent.parent / "sql" / "02_posting_schema.sql"

pytestmark = pytest.mark.skipif(
    not all([MIGRATOR_DSN, RUNTIME_DSN]),
    reason="isolated arvo_m0_spike DSNs not configured",
)


@pytest.fixture()
def post_env() -> dict[str, object]:
    with psycopg.connect(MIGRATOR_DSN) as conn, conn.transaction(), conn.cursor() as cur:
        cur.execute("SELECT current_database()")
        assert cur.fetchone()[0] == "arvo_m0_spike"
        cur.execute("DROP SCHEMA IF EXISTS spike_post CASCADE")
        cur.execute(SQL_FILE.read_text(encoding="utf-8"))
        org_id, other_org_id = uuid4(), uuid4()
        actor_id, period_id = uuid4(), uuid4()
        wh_id, sku_id = uuid4(), uuid4()
        cur.execute(
            "INSERT INTO spike_post.fiscal_periods (id, organization_id, name, status) VALUES (%s, %s, 'FY26-M12', 'OPEN')",
            (period_id, org_id),
        )
        return {
            "org_id": org_id,
            "other_org_id": other_org_id,
            "actor_id": actor_id,
            "period_id": period_id,
            "wh_id": wh_id,
            "sku_id": sku_id,
        }


def test_receipt_idempotency_conflict_and_rollback(post_env: dict[str, object]) -> None:
    cmd = ReceiptCommand(
        organization_id=post_env["org_id"],
        actor_id=post_env["actor_id"],
        fiscal_period_id=post_env["period_id"],
        warehouse_id=post_env["wh_id"],
        variant_id=post_env["sku_id"],
        qty=Decimal(10),
        unit_cost=Decimal("25.50"),
        idempotency_key="rcpt-1",
    )
    with psycopg.connect(RUNTIME_DSN) as conn:
        with pytest.raises(SimulatedFaultError):
            post_receipt(conn, cmd, fail_before_outbox=True)
        with conn.transaction(), conn.cursor() as cur:
            set_tenant_context(cur, post_env["org_id"])
            cur.execute("SELECT COUNT(*) FROM spike_post.stock_movements")
            assert cur.fetchone()[0] == 0
            cur.execute("SELECT COUNT(*) FROM spike_post.journal_entries")
            assert cur.fetchone()[0] == 0

        first = post_receipt(conn, cmd)
        replay = post_receipt(conn, cmd)
        assert not first.replayed and replay.replayed
        assert first.posting_id == replay.posting_id
        assert first.value == Decimal("255.00")

        changed_raw = ReceiptCommand(**{**cmd.__dict__, "qty": Decimal("10.0000001")})
        with pytest.raises(IdempotencyConflictError):
            post_receipt(conn, changed_raw)

        changed = ReceiptCommand(**{**cmd.__dict__, "qty": Decimal(11)})
        with pytest.raises(IdempotencyConflictError):
            post_receipt(conn, changed)


def test_concurrent_duplicate_post_receipt(post_env: dict[str, object]) -> None:
    cmd = ReceiptCommand(
        organization_id=post_env["org_id"],
        actor_id=post_env["actor_id"],
        fiscal_period_id=post_env["period_id"],
        warehouse_id=post_env["wh_id"],
        variant_id=post_env["sku_id"],
        qty=Decimal(4),
        unit_cost=Decimal("12.50"),
        idempotency_key="dup-race",
    )
    barrier = Barrier(2)

    def run_same(_: int) -> tuple[object, bool]:
        with psycopg.connect(RUNTIME_DSN) as conn:
            barrier.wait(timeout=5)
            outcome = post_receipt(conn, cmd)
            return outcome.posting_id, outcome.replayed

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(run_same, [1, 2]))
    assert results[0][0] == results[1][0]
    assert sorted(r[1] for r in results) == [False, True]


def test_concurrent_duplicate_post_receipt_different_hash(post_env: dict[str, object]) -> None:
    cmd_a = ReceiptCommand(
        organization_id=post_env["org_id"],
        actor_id=post_env["actor_id"],
        fiscal_period_id=post_env["period_id"],
        warehouse_id=post_env["wh_id"],
        variant_id=post_env["sku_id"],
        qty=Decimal(4),
        unit_cost=Decimal("12.50"),
        idempotency_key="dup-diff",
    )
    cmd_b = ReceiptCommand(**{**cmd_a.__dict__, "qty": Decimal(5)})
    barrier = Barrier(2)

    def run(cmd: ReceiptCommand) -> str:
        with psycopg.connect(RUNTIME_DSN) as conn:
            barrier.wait(timeout=5)
            try:
                post_receipt(conn, cmd)
                return "OK"
            except IdempotencyConflictError:
                return "CONFLICT"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = sorted(pool.map(run, [cmd_a, cmd_b]))
    assert outcomes == ["CONFLICT", "OK"]


def test_concurrent_reserve_last_stock(post_env: dict[str, object]) -> None:
    cmd = ReceiptCommand(
        organization_id=post_env["org_id"],
        actor_id=post_env["actor_id"],
        fiscal_period_id=post_env["period_id"],
        warehouse_id=post_env["wh_id"],
        variant_id=post_env["sku_id"],
        qty=Decimal(10),
        unit_cost=Decimal("10.00"),
        idempotency_key="seed-10",
    )
    with psycopg.connect(RUNTIME_DSN) as conn:
        post_receipt(conn, cmd)

    barrier = Barrier(2)

    def attempt(_: int) -> str:
        with psycopg.connect(RUNTIME_DSN) as conn:
            barrier.wait(timeout=5)
            try:
                reserve_stock(conn, post_env["org_id"], post_env["wh_id"], post_env["sku_id"], Decimal(7))
                return "OK"
            except InsufficientStockError:
                return "DENIED"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = sorted(pool.map(attempt, [1, 2]))
    assert outcomes == ["DENIED", "OK"]


def test_journal_triggers_immutability_and_post_commit_append(post_env: dict[str, object]) -> None:
    with psycopg.connect(RUNTIME_DSN) as conn:
        with pytest.raises(errors.RaiseException, match="journal_entry_not_posted"), conn.transaction(), conn.cursor() as cur:
            set_tenant_context(cur, post_env["org_id"])
            cur.execute(
                """
                INSERT INTO spike_post.journal_entries
                    (id, organization_id, fiscal_period_id, posting_id, description, status)
                VALUES (%s, %s, %s, %s, 'lingering-draft', 'DRAFT')
                """,
                (uuid4(), post_env["org_id"], post_env["period_id"], uuid4()),
            )

        with pytest.raises(errors.RaiseException, match="journal_requires_two_lines"), conn.transaction(), conn.cursor() as cur:
            set_tenant_context(cur, post_env["org_id"])
            je_id = uuid4()
            cur.execute(
                """
                INSERT INTO spike_post.journal_entries
                    (id, organization_id, fiscal_period_id, posting_id, description, status)
                VALUES (%s, %s, %s, %s, 'one-line', 'DRAFT')
                """,
                (je_id, post_env["org_id"], post_env["period_id"], uuid4()),
            )
            cur.execute(
                """
                INSERT INTO spike_post.journal_entry_lines
                    (id, organization_id, journal_entry_id, line_no, account_code, debit, credit)
                VALUES (%s, %s, %s, 1, 'A', 10.00, 0)
                """,
                (uuid4(), post_env["org_id"], je_id),
            )
            cur.execute(
                "UPDATE spike_post.journal_entries SET status = 'POSTED' WHERE id = %s",
                (je_id,),
            )

        with pytest.raises(errors.RaiseException, match="journal_unbalanced"), conn.transaction(), conn.cursor() as cur:
            set_tenant_context(cur, post_env["org_id"])
            je_id = uuid4()
            cur.execute(
                """
                INSERT INTO spike_post.journal_entries
                    (id, organization_id, fiscal_period_id, posting_id, description, status)
                VALUES (%s, %s, %s, %s, 'bad', 'DRAFT')
                """,
                (je_id, post_env["org_id"], post_env["period_id"], uuid4()),
            )
            cur.execute(
                """
                INSERT INTO spike_post.journal_entry_lines
                    (id, organization_id, journal_entry_id, line_no, account_code, debit, credit)
                VALUES (%s, %s, %s, 1, 'A', 10.00, 0), (%s, %s, %s, 2, 'B', 0, 9.00)
                """,
                (uuid4(), post_env["org_id"], je_id, uuid4(), post_env["org_id"], je_id),
            )
            cur.execute(
                "UPDATE spike_post.journal_entries SET status = 'POSTED' WHERE id = %s",
                (je_id,),
            )

        posted = post_receipt(
            conn,
            ReceiptCommand(
                organization_id=post_env["org_id"],
                actor_id=post_env["actor_id"],
                fiscal_period_id=post_env["period_id"],
                warehouse_id=post_env["wh_id"],
                variant_id=post_env["sku_id"],
                qty=Decimal(5),
                unit_cost=Decimal("20.00"),
                idempotency_key="rcpt-imm",
            ),
        )

        with pytest.raises(errors.RaiseException, match="journal_entry_not_draft"), conn.transaction(), conn.cursor() as cur:
            set_tenant_context(cur, post_env["org_id"])
            cur.execute(
                """
                INSERT INTO spike_post.journal_entry_lines
                    (id, organization_id, journal_entry_id, line_no, account_code, debit, credit)
                VALUES (%s, %s, %s, 3, 'C', 50.00, 0), (%s, %s, %s, 4, 'D', 0, 50.00)
                """,
                (
                    uuid4(),
                    post_env["org_id"],
                    posted.journal_entry_id,
                    uuid4(),
                    post_env["org_id"],
                    posted.journal_entry_id,
                ),
            )

        with pytest.raises(errors.InsufficientPrivilege), conn.transaction(), conn.cursor() as cur:
            set_tenant_context(cur, post_env["org_id"])
            cur.execute(
                "UPDATE spike_post.journal_entries SET description = 'x' WHERE id = %s",
                (posted.journal_entry_id,),
            )

        with pytest.raises(errors.InsufficientPrivilege), conn.transaction(), conn.cursor() as cur:
            set_tenant_context(cur, post_env["org_id"])
            cur.execute("DELETE FROM spike_post.stock_movements WHERE id = %s", (posted.movement_id,))

    with psycopg.connect(MIGRATOR_DSN) as conn:
        with pytest.raises(errors.RaiseException, match="immutable_ledger_row"), conn.transaction(), conn.cursor() as cur:
            draft_id = uuid4()
            cur.execute(
                """
                INSERT INTO spike_post.journal_entries
                    (id, organization_id, fiscal_period_id, posting_id, description, status)
                VALUES (%s, %s, %s, %s, 'draft-tamper', 'DRAFT')
                """,
                (draft_id, post_env["org_id"], post_env["period_id"], uuid4()),
            )
            cur.execute(
                "UPDATE spike_post.journal_entries SET description = 'tampered', status = 'POSTED' WHERE id = %s",
                (draft_id,),
            )
        for sql, params in (
            ("UPDATE spike_post.stock_movements SET qty_delta = 99 WHERE id = %s", (posted.movement_id,)),
            ("DELETE FROM spike_post.stock_movements WHERE id = %s", (posted.movement_id,)),
            ("UPDATE spike_post.journal_entries SET description = 'x' WHERE id = %s", (posted.journal_entry_id,)),
            ("UPDATE spike_post.journal_entries SET status = 'DRAFT' WHERE id = %s", (posted.journal_entry_id,)),
            ("DELETE FROM spike_post.journal_entries WHERE id = %s", (posted.journal_entry_id,)),
            (
                "UPDATE spike_post.journal_entry_lines SET debit = 1 WHERE journal_entry_id = %s",
                (posted.journal_entry_id,),
            ),
            (
                "DELETE FROM spike_post.journal_entry_lines WHERE journal_entry_id = %s",
                (posted.journal_entry_id,),
            ),
        ):
            with pytest.raises(errors.RaiseException, match="immutable_ledger_row"), conn.transaction(), conn.cursor() as cur:
                cur.execute(sql, params)


def test_reversal_validation_outbox_replay_and_concurrency(post_env: dict[str, object]) -> None:
    with psycopg.connect(RUNTIME_DSN) as conn:
        posted = post_receipt(
            conn,
            ReceiptCommand(
                organization_id=post_env["org_id"],
                actor_id=post_env["actor_id"],
                fiscal_period_id=post_env["period_id"],
                warehouse_id=post_env["wh_id"],
                variant_id=post_env["sku_id"],
                qty=Decimal(5),
                unit_cost=Decimal("20.00"),
                idempotency_key="rcpt-rev",
            ),
        )
        with pytest.raises(NotFoundError):
            reverse_receipt(
                conn,
                post_env["org_id"],
                post_env["actor_id"],
                post_env["period_id"],
                uuid4(),
                "rev-missing",
            )

        with psycopg.connect(MIGRATOR_DSN) as mconn, mconn.transaction(), mconn.cursor() as mcur:
            other_period = uuid4()
            mcur.execute(
                "INSERT INTO spike_post.fiscal_periods (id, organization_id, name, status) VALUES (%s, %s, 'FY26-M12', 'OPEN')",
                (other_period, post_env["other_org_id"]),
            )
        with pytest.raises(NotFoundError):
            reverse_receipt(
                conn,
                post_env["other_org_id"],
                post_env["actor_id"],
                other_period,
                posted.posting_id,
                "rev-cross-tenant",
            )

        barrier = Barrier(2)

        def race_rev(key: str) -> str:
            with psycopg.connect(RUNTIME_DSN) as rconn:
                barrier.wait(timeout=5)
                try:
                    reverse_receipt(
                        rconn,
                        post_env["org_id"],
                        post_env["actor_id"],
                        post_env["period_id"],
                        posted.posting_id,
                        key,
                    )
                    return "OK"
                except AlreadyReversedError:
                    return "ALREADY_REVERSED"

        with ThreadPoolExecutor(max_workers=2) as pool:
            race_results = list(pool.map(race_rev, ["rev-a", "rev-b"]))
        assert sorted(race_results) == ["ALREADY_REVERSED", "OK"]
        winner_key = "rev-a" if race_results[0] == "OK" else "rev-b"

        replay = reverse_receipt(
            conn,
            post_env["org_id"],
            post_env["actor_id"],
            post_env["period_id"],
            posted.posting_id,
            winner_key,
        )
        assert replay.replayed

        with pytest.raises(AlreadyReversedError):
            reverse_receipt(
                conn,
                post_env["org_id"],
                post_env["actor_id"],
                post_env["period_id"],
                posted.posting_id,
                "rev-seq",
            )

        with pytest.raises(AlreadyReversedError):
            reverse_receipt(
                conn,
                post_env["org_id"],
                post_env["actor_id"],
                post_env["period_id"],
                replay.posting_id,
                "rev-of-rev",
            )

        with conn.transaction(), conn.cursor() as cur:
            set_tenant_context(cur, post_env["org_id"])
            cur.execute(
                "SELECT on_hand, inventory_value FROM spike_post.stock_balances WHERE organization_id = %s",
                (post_env["org_id"],),
            )
            balance_qty, balance_val = cur.fetchone()
            cur.execute(
                "SELECT COALESCE(SUM(qty_delta), 0), COALESCE(SUM(value_delta), 0) FROM spike_post.stock_movements WHERE organization_id = %s",
                (post_env["org_id"],),
            )
            assert (balance_qty, balance_val) == cur.fetchone() == (Decimal(0), Decimal("0.00"))
            cur.execute(
                "SELECT COALESCE(SUM(debit) - SUM(credit), 0) FROM spike_post.journal_entry_lines WHERE organization_id = %s",
                (post_env["org_id"],),
            )
            assert cur.fetchone()[0] == Decimal("0.00")
            cur.execute(
                "SELECT event_type FROM spike_post.outbox_events WHERE organization_id = %s ORDER BY event_type",
                (post_env["org_id"],),
            )
            assert [r[0] for r in cur.fetchall()] == ["stock.receipt.posted", "stock.receipt.reversed"]

        close_period(conn, post_env["org_id"], post_env["period_id"])
        with pytest.raises(ClosedPeriodError):
            close_period(conn, post_env["org_id"], post_env["period_id"])
        with pytest.raises(ClosedPeriodError):
            reverse_receipt(
                conn,
                post_env["org_id"],
                post_env["actor_id"],
                post_env["period_id"],
                posted.posting_id,
                "rev-closed",
            )


def test_post_vs_close_period_serializes(post_env: dict[str, object]) -> None:
    barrier = Barrier(2)

    def do_post() -> str:
        with psycopg.connect(RUNTIME_DSN) as conn:
            barrier.wait(timeout=5)
            try:
                post_receipt(
                    conn,
                    ReceiptCommand(
                        organization_id=post_env["org_id"],
                        actor_id=post_env["actor_id"],
                        fiscal_period_id=post_env["period_id"],
                        warehouse_id=post_env["wh_id"],
                        variant_id=post_env["sku_id"],
                        qty=Decimal(2),
                        unit_cost=Decimal("10.00"),
                        idempotency_key="race-post",
                    ),
                )
                return "POSTED"
            except ClosedPeriodError:
                return "CLOSED"

    def do_close() -> str:
        with psycopg.connect(RUNTIME_DSN) as conn:
            barrier.wait(timeout=5)
            close_period(conn, post_env["org_id"], post_env["period_id"])
            return "CLOSED_OK"

    with ThreadPoolExecutor(max_workers=2) as pool:
        f_post = pool.submit(do_post)
        f_close = pool.submit(do_close)
        post_result = f_post.result()
        close_result = f_close.result()
    assert close_result == "CLOSED_OK"
    assert post_result in {"POSTED", "CLOSED"}
    with psycopg.connect(RUNTIME_DSN) as conn, conn.transaction(), conn.cursor() as cur:
        set_tenant_context(cur, post_env["org_id"])
        cur.execute(
            "SELECT status FROM spike_post.fiscal_periods WHERE id = %s",
            (post_env["period_id"],),
        )
        assert cur.fetchone()[0] == "CLOSED"
        cur.execute(
            "SELECT COUNT(*) FROM spike_post.journal_entries WHERE organization_id = %s",
            (post_env["org_id"],),
        )
        expected = 1 if post_result == "POSTED" else 0
        assert cur.fetchone()[0] == expected
