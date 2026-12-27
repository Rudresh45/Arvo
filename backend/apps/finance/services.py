# services.py - Validates balanced Decimal journals, fiscal periods, and AR/AP billing settlement rules.
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from apps.finance.models import FiscalPeriodStatus


@dataclass(frozen=True)
class JournalLineSpec:
    account_code: str
    debit: Decimal = Decimal("0.00")
    credit: Decimal = Decimal("0.00")


def _require_decimal(value: Decimal, field: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, Decimal):
        raise TypeError(f"{field} must be Decimal")
    if not value.is_finite():
        raise ValueError(f"{field} must be finite")
    return value


def validate_balanced_lines(lines: Sequence[JournalLineSpec]) -> tuple[Decimal, Decimal]:
    if len(lines) < 2:
        raise ValueError("journal requires at least two lines")
    total_dr = Decimal("0.00")
    total_cr = Decimal("0.00")
    for line in lines:
        debit = _require_decimal(line.debit, "debit")
        credit = _require_decimal(line.credit, "credit")
        if debit < 0 or credit < 0:
            raise ValueError("journal amounts must be non-negative")
        if (debit > 0 and credit > 0) or (debit == 0 and credit == 0):
            raise ValueError("journal line must have exactly one positive side")
        total_dr += debit
        total_cr += credit
    if total_dr != total_cr:
        raise ValueError(f"unbalanced journal dr={total_dr} cr={total_cr}")
    return total_dr, total_cr


def assert_period_open(status: str) -> None:
    if status != FiscalPeriodStatus.OPEN:
        raise ValueError(f"fiscal period is not open: {status}")


def validate_allocation_amount(
    *,
    amount: Decimal,
    unapplied_payment: Decimal,
    outstanding_item: Decimal,
) -> Decimal:
    amt = _require_decimal(amount, "amount")
    unapplied = _require_decimal(unapplied_payment, "unapplied_payment")
    outstanding = _require_decimal(outstanding_item, "outstanding_item")
    if amt <= 0:
        raise ValueError("allocation amount must be positive")
    if amt > unapplied:
        raise ValueError("allocation exceeds unapplied payment amount")
    if amt > outstanding:
        raise ValueError("allocation exceeds open item outstanding amount")
    return outstanding - amt


def compute_bill_match_variance(
    *,
    recognized_receipt_value: Decimal,
    billed_net_value: Decimal,
) -> Decimal:
    receipt_val = _require_decimal(recognized_receipt_value, "recognized_receipt_value")
    billed_val = _require_decimal(billed_net_value, "billed_net_value")
    return billed_val - receipt_val
