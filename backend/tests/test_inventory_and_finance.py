# test_inventory_and_finance.py - Verifies inventory costing, availability, journal balance, and RLS helper SQL.
from decimal import Decimal

import pytest

from apps.finance.models import FiscalPeriodStatus, JournalEntry, JournalEntryLine
from apps.finance.services import JournalLineSpec, assert_period_open, validate_balanced_lines
from apps.inventory.models import StockBalance, StockMovement
from apps.inventory.services import compute_moving_average, ensure_available_stock
from common.db.rls_sql import build_tenant_rls_sql


def test_moving_average_and_stock_guards() -> None:
    qty, val, avg = compute_moving_average(
        on_hand=Decimal(100),
        inventory_value=Decimal("10000.00"),
        qty_delta=Decimal(50),
        value_delta=Decimal("6500.00"),
    )
    assert (qty, val, avg) == (Decimal("150.000000"), Decimal("16500.00"), Decimal("110.00"))
    assert compute_moving_average(
        on_hand=Decimal(10),
        inventory_value=Decimal("100.00"),
        qty_delta=Decimal(-10),
        value_delta=Decimal("-100.00"),
    ) == (Decimal("0.000000"), Decimal("0.00"), Decimal("0.00"))

    with pytest.raises(ValueError, match="negative stock"):
        compute_moving_average(
            on_hand=Decimal(5),
            inventory_value=Decimal("50.00"),
            qty_delta=Decimal(-6),
            value_delta=Decimal("-60.00"),
        )
    with pytest.raises(TypeError):
        compute_moving_average(
            on_hand=5.0,  # type: ignore[arg-type]
            inventory_value=Decimal("50.00"),
            qty_delta=Decimal(1),
            value_delta=Decimal("10.00"),
        )
    ensure_available_stock(on_hand=Decimal(10), reserved=Decimal(3), requested=Decimal(7))
    with pytest.raises(ValueError, match="insufficient available"):
        ensure_available_stock(on_hand=Decimal(10), reserved=Decimal(3), requested=Decimal(8))


def test_journal_balance_and_period_guards() -> None:
    dr, cr = validate_balanced_lines(
        [
            JournalLineSpec("INV", debit=Decimal("100.00")),
            JournalLineSpec("GRNI", credit=Decimal("100.00")),
        ]
    )
    assert dr == cr == Decimal("100.00")
    with pytest.raises(ValueError, match="at least two"):
        validate_balanced_lines([JournalLineSpec("INV", debit=Decimal("10.00"))])
    with pytest.raises(ValueError, match="unbalanced"):
        validate_balanced_lines(
            [
                JournalLineSpec("INV", debit=Decimal("10.00")),
                JournalLineSpec("GRNI", credit=Decimal("9.99")),
            ]
        )
    assert_period_open(FiscalPeriodStatus.OPEN)
    with pytest.raises(ValueError, match="not open"):
        assert_period_open(FiscalPeriodStatus.CLOSED)


def test_rls_sql_helper_and_ledger_constraints() -> None:
    fwd, rev = build_tenant_rls_sql(
        tables=("t1",),
        composite_fks=(("t1", "fk_t1", "p_id", "p"),),
        immutable_tables=("t1",),
    )
    assert "ENABLE ROW LEVEL SECURITY" in fwd
    assert "FORCE ROW LEVEL SECURITY" in fwd
    assert "FOREIGN KEY (organization_id, p_id) REFERENCES p (organization_id, id)" in fwd
    assert "CREATE TRIGGER t1_immutable" in fwd
    assert "DROP TRIGGER IF EXISTS t1_immutable ON t1;" in rev
    assert "DROP POLICY IF EXISTS t1_tenant_isolation ON t1;" in rev
    assert {"stock_bal_valid_quantities", "stock_bal_valid_value"}.issubset(
        {c.name for c in StockBalance._meta.constraints}
    )
    assert "stock_mov_one_reversal_uniq" in {c.name for c in StockMovement._meta.constraints}
    assert "je_one_reversal_uniq" in {c.name for c in JournalEntry._meta.constraints}
    assert "jl_exactly_one_positive_side" in {c.name for c in JournalEntryLine._meta.constraints}
