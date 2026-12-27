# test_posting_unit.py - Verifies Decimal arithmetic, hashing, journal rules, and stack imports.
from decimal import Decimal
from uuid import uuid4

import django
import drf_spectacular
import psycopg
import pytest
import rest_framework

from posting_spike import (
    JournalLineDraft,
    UnbalancedJournalError,
    hash_payload,
    round_money,
    round_qty,
    validate_journal_lines,
)


def test_stack_imports_match_baseline() -> None:
    assert django.VERSION[:2] == (5, 2)
    assert rest_framework.__version__.startswith("3.")
    assert drf_spectacular.__version__.startswith("0.")
    assert psycopg.__version__.startswith("3.")


def test_decimal_rounding_rejects_float() -> None:
    assert round_money(Decimal("10.005")) == Decimal("10.01")
    assert round_qty(Decimal("3.1234567")) == Decimal("3.123457")
    with pytest.raises(TypeError):
        round_money(10.0)
    with pytest.raises(TypeError):
        round_qty(1.5)


def test_payload_hash_is_deterministic_and_rejects_float() -> None:
    uid = uuid4()
    h1 = hash_payload({"b": Decimal("10.00"), "a": uid})
    h2 = hash_payload({"a": uid, "b": Decimal("10.0")})
    h3 = hash_payload({"a": uid, "b": Decimal("10.01")})
    assert h1 == h2
    assert h1 != h3
    with pytest.raises(TypeError):
        hash_payload({"amount": 10.5})


def test_validate_journal_lines_accepts_balanced_only() -> None:
    dr, cr = validate_journal_lines(
        (
            JournalLineDraft(account_code="INVENTORY_SYNTH", debit=Decimal("100.00")),
            JournalLineDraft(account_code="GRNI_SYNTH", credit=Decimal("100.00")),
        )
    )
    assert dr == cr == Decimal("100.00")

    with pytest.raises(UnbalancedJournalError):
        validate_journal_lines((JournalLineDraft(account_code="A", debit=Decimal("10.00")),))

    with pytest.raises(UnbalancedJournalError):
        validate_journal_lines(
            (
                JournalLineDraft(account_code="A", debit=Decimal("10.00")),
                JournalLineDraft(account_code="B", credit=Decimal("9.99")),
            )
        )

    with pytest.raises(UnbalancedJournalError):
        validate_journal_lines(
            (
                JournalLineDraft(account_code="A", debit=Decimal("10.00"), credit=Decimal("10.00")),
                JournalLineDraft(account_code="B", credit=Decimal("10.00")),
            )
        )

    with pytest.raises(UnbalancedJournalError):
        validate_journal_lines(
            (
                JournalLineDraft(account_code="A", debit=Decimal("-1.00")),
                JournalLineDraft(account_code="B", credit=Decimal("-1.00")),
            )
        )
