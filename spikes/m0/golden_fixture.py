# golden_fixture.py - Implements synthetic Decimal golden accounting trace pending CA approval.
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from posting_spike import (
    JournalLineDraft,
    require_decimal,
    round_money,
    round_qty,
    validate_journal_lines,
)

ZERO_QTY = Decimal("0.000000")
ZERO_MONEY = Decimal("0.00")


@dataclass
class SyntheticLedger:
    on_hand: Decimal = ZERO_QTY
    reserved: Decimal = ZERO_QTY
    inventory_value: Decimal = ZERO_MONEY
    avg_unit_cost: Decimal = ZERO_MONEY
    ar_open: Decimal = ZERO_MONEY
    ap_open: Decimal = ZERO_MONEY
    journal_lines: list[JournalLineDraft] = field(default_factory=list)

    @property
    def available(self) -> Decimal:
        return self.on_hand - self.reserved

    def _post(self, *lines: JournalLineDraft) -> None:
        validate_journal_lines(lines)
        self.journal_lines.extend(lines)

    def _recompute_avg_cost(self) -> None:
        if self.on_hand == ZERO_QTY:
            self.inventory_value = ZERO_MONEY
            self.avg_unit_cost = ZERO_MONEY
            return
        self.avg_unit_cost = round_money(self.inventory_value / self.on_hand)

    def post_opening(self, qty: Decimal, unit_cost: Decimal) -> Decimal:
        q = round_qty(qty)
        cost = require_decimal(unit_cost, "unit_cost")
        if q <= ZERO_QTY or cost < ZERO_MONEY:
            raise ValueError("opening qty must be positive and unit cost non-negative")
        value = round_money(q * cost)
        self.on_hand += q
        self.inventory_value += value
        self._recompute_avg_cost()
        self._post(
            JournalLineDraft("INVENTORY_SYNTH", debit=value),
            JournalLineDraft("OPENING_EQUITY_SYNTH", credit=value),
        )
        return value

    def post_receipt(self, qty: Decimal, unit_cost: Decimal) -> Decimal:
        q = round_qty(qty)
        cost = require_decimal(unit_cost, "unit_cost")
        if q <= ZERO_QTY or cost < ZERO_MONEY:
            raise ValueError("receipt qty must be positive and unit cost non-negative")
        value = round_money(q * cost)
        self.on_hand += q
        self.inventory_value += value
        self._recompute_avg_cost()
        self._post(
            JournalLineDraft("INVENTORY_SYNTH", debit=value),
            JournalLineDraft("GRNI_SYNTH", credit=value),
        )
        return value

    def post_supplier_bill(self, amount: Decimal) -> None:
        amt = round_money(amount)
        if amt <= ZERO_MONEY:
            raise ValueError("bill amount must be positive")
        self.ap_open += amt
        self._post(
            JournalLineDraft("GRNI_SYNTH", debit=amt),
            JournalLineDraft("AP_SYNTH", credit=amt),
        )

    def reserve(self, qty: Decimal) -> None:
        q = round_qty(qty)
        if q <= ZERO_QTY:
            raise ValueError("reserve qty must be positive")
        if q > self.available:
            raise ValueError("insufficient available stock")
        self.reserved += q

    def dispatch(self, qty: Decimal) -> Decimal:
        q = round_qty(qty)
        if q <= ZERO_QTY:
            raise ValueError("dispatch qty must be positive")
        if q > self.on_hand:
            raise ValueError("insufficient stock")
        release = min(self.reserved, q)
        if q == self.on_hand:
            cost_value = self.inventory_value
        else:
            cost_value = round_money(q * self.avg_unit_cost)
        self.reserved -= release
        self.on_hand -= q
        self.inventory_value -= cost_value
        self._recompute_avg_cost()
        self._post(
            JournalLineDraft("COGS_SYNTH", debit=cost_value),
            JournalLineDraft("INVENTORY_SYNTH", credit=cost_value),
        )
        return cost_value

    def post_invoice(self, qty: Decimal, unit_price: Decimal) -> Decimal:
        q = round_qty(qty)
        price = require_decimal(unit_price, "unit_price")
        if q <= ZERO_QTY or price <= ZERO_MONEY:
            raise ValueError("invoice qty and price must be positive")
        amount = round_money(q * price)
        self.ar_open += amount
        self._post(
            JournalLineDraft("AR_SYNTH", debit=amount),
            JournalLineDraft("REVENUE_SYNTH", credit=amount),
        )
        return amount

    def receive_customer_payment(self, amount: Decimal) -> None:
        amt = round_money(amount)
        if amt <= ZERO_MONEY:
            raise ValueError("payment amount must be positive")
        if amt > self.ar_open:
            raise ValueError("payment exceeds open receivable")
        self.ar_open -= amt
        self._post(
            JournalLineDraft("CASH_SYNTH", debit=amt),
            JournalLineDraft("AR_SYNTH", credit=amt),
        )

    def post_sales_return(self, qty: Decimal, unit_price: Decimal, unit_cost: Decimal) -> None:
        q = round_qty(qty)
        price = require_decimal(unit_price, "unit_price")
        cost = require_decimal(unit_cost, "unit_cost")
        if q <= ZERO_QTY or price <= ZERO_MONEY or cost < ZERO_MONEY:
            raise ValueError("invalid sales return quantities or amounts")
        rev_amount = round_money(q * price)
        cost_amount = round_money(q * cost)
        if rev_amount > self.ar_open:
            raise ValueError("return exceeds open receivable")
        self.ar_open -= rev_amount
        self.on_hand += q
        self.inventory_value += cost_amount
        self._recompute_avg_cost()
        self._post(
            JournalLineDraft("REVENUE_RETURNS_SYNTH", debit=rev_amount),
            JournalLineDraft("AR_SYNTH", credit=rev_amount),
            JournalLineDraft("INVENTORY_SYNTH", debit=cost_amount),
            JournalLineDraft("COGS_SYNTH", credit=cost_amount),
        )

    def pay_supplier(self, amount: Decimal) -> None:
        amt = round_money(amount)
        if amt <= ZERO_MONEY:
            raise ValueError("payment amount must be positive")
        if amt > self.ap_open:
            raise ValueError("payment exceeds open payable")
        self.ap_open -= amt
        self._post(
            JournalLineDraft("AP_SYNTH", debit=amt),
            JournalLineDraft("CASH_SYNTH", credit=amt),
        )

    def account_balances(self) -> dict[str, Decimal]:
        totals: dict[str, Decimal] = {}
        for line in self.journal_lines:
            totals[line.account_code] = totals.get(line.account_code, ZERO_MONEY) + line.debit - line.credit
        return totals


def run_synthetic_golden_trace() -> SyntheticLedger:
    ledger = SyntheticLedger()
    ledger.post_opening(Decimal(100), Decimal("100.00"))
    ledger.post_receipt(Decimal(50), Decimal("130.00"))
    ledger.post_supplier_bill(Decimal("6500.00"))
    ledger.reserve(Decimal(60))
    ledger.dispatch(Decimal(60))
    ledger.post_invoice(Decimal(60), Decimal("200.00"))
    ledger.receive_customer_payment(Decimal("5000.00"))
    ledger.post_sales_return(Decimal(10), Decimal("200.00"), Decimal("110.00"))
    ledger.pay_supplier(Decimal("4000.00"))
    return ledger
