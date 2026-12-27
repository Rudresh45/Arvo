# services.py - Validates balanced Decimal journal drafts and fiscal period status.
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from apps.finance.models import FiscalPeriodStatus


@dataclass(frozen=True)
class JournalLineSpec:
    account_code: str
    debit: Decimal = Decimal("0.00")
    credit: Decimal = Decimal("0.00")


def validate_balanced_lines(lines: Sequence[JournalLineSpec]) -> tuple[Decimal, Decimal]:
    if len(lines) < 2:
        raise ValueError("journal requires at least two lines")
    total_dr = Decimal("0.00")
    total_cr = Decimal("0.00")
    for line in lines:
        if isinstance(line.debit, bool) or not isinstance(line.debit, Decimal):
            raise TypeError("debit must be Decimal")
        if isinstance(line.credit, bool) or not isinstance(line.credit, Decimal):
            raise TypeError("credit must be Decimal")
        if not line.debit.is_finite() or not line.credit.is_finite():
            raise ValueError("journal amounts must be finite")
        if line.debit < 0 or line.credit < 0:
            raise ValueError("journal amounts must be non-negative")
        if (line.debit > 0 and line.credit > 0) or (line.debit == 0 and line.credit == 0):
            raise ValueError("journal line must have exactly one positive side")
        total_dr += line.debit
        total_cr += line.credit
    if total_dr != total_cr:
        raise ValueError(f"unbalanced journal dr={total_dr} cr={total_cr}")
    return total_dr, total_cr


def assert_period_open(status: str) -> None:
    if status != FiscalPeriodStatus.OPEN:
        raise ValueError(f"fiscal period is not open: {status}")
