# test_golden_fixture.py - Tests synthetic Decimal golden accounting fixture pending CA approval.
from decimal import Decimal

import pytest

from golden_fixture import SyntheticLedger, run_synthetic_golden_trace


def test_synthetic_golden_trace_reconciles_stock_and_gl() -> None:
    ledger = run_synthetic_golden_trace()
    assert ledger.on_hand == Decimal("100.000000")
    assert ledger.reserved == Decimal("0.000000")
    assert ledger.available == Decimal("100.000000")
    assert ledger.inventory_value == Decimal("11000.00")
    assert ledger.avg_unit_cost == Decimal("110.00")

    total_dr = sum((line.debit for line in ledger.journal_lines), Decimal("0.00"))
    total_cr = sum((line.credit for line in ledger.journal_lines), Decimal("0.00"))
    assert total_dr == total_cr == Decimal("53700.00")

    balances = ledger.account_balances()
    assert balances["INVENTORY_SYNTH"] == Decimal("11000.00")
    assert balances["OPENING_EQUITY_SYNTH"] == Decimal("-10000.00")
    assert balances["GRNI_SYNTH"] == Decimal("0.00")
    assert balances["AP_SYNTH"] == Decimal("-2500.00")
    assert balances["AR_SYNTH"] == Decimal("5000.00")
    assert balances["CASH_SYNTH"] == Decimal("1000.00")
    assert balances["REVENUE_SYNTH"] == Decimal("-12000.00")
    assert balances["REVENUE_RETURNS_SYNTH"] == Decimal("2000.00")
    assert balances["COGS_SYNTH"] == Decimal("5500.00")

    assert balances["INVENTORY_SYNTH"] == ledger.inventory_value
    assert ledger.ar_open == Decimal("5000.00")
    assert ledger.ap_open == Decimal("2500.00")
    assert sum(balances.values(), Decimal("0.00")) == Decimal("0.00")


def test_synthetic_ledger_rejects_oversell_and_invalid_amounts() -> None:
    ledger = SyntheticLedger()
    ledger.post_opening(qty=Decimal(10), unit_cost=Decimal("50.00"))

    with pytest.raises(ValueError, match="insufficient available stock"):
        ledger.reserve(Decimal(11))

    ledger.reserve(Decimal(6))
    with pytest.raises(ValueError, match="insufficient available stock"):
        ledger.reserve(Decimal(5))

    with pytest.raises(ValueError, match="insufficient stock"):
        ledger.dispatch(Decimal(11))

    with pytest.raises(TypeError):
        ledger.post_receipt(qty=1.5, unit_cost=Decimal("10.00"))  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="positive"):
        ledger.post_receipt(qty=Decimal(0), unit_cost=Decimal("10.00"))

    with pytest.raises(ValueError, match="exceeds open receivable"):
        ledger.receive_customer_payment(Decimal("1.00"))

    with pytest.raises(ValueError, match="exceeds open payable"):
        ledger.pay_supplier(Decimal("1.00"))


def test_synthetic_ledger_zero_stock_resets_inventory_value_and_avg_cost() -> None:
    ledger = SyntheticLedger()
    ledger.post_opening(qty=Decimal(5), unit_cost=Decimal("40.00"))
    ledger.dispatch(Decimal(5))
    assert ledger.on_hand == Decimal("0.000000")
    assert ledger.inventory_value == Decimal("0.00")
    assert ledger.avg_unit_cost == Decimal("0.00")
