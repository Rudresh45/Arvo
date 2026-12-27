# test_posting_unit.py - Verifies Decimal arithmetic, hashing, journal rules, and stack imports.
from decimal import Decimal
from unittest.mock import MagicMock
from uuid import uuid4

import django
import drf_spectacular
import psycopg
import pytest
import rest_framework

from posting_spike import (
    JournalLineDraft,
    UnbalancedJournalError,
    compute_receipt_value,
    hash_payload,
    round_money,
    round_qty,
    set_tenant_context,
    validate_journal_lines,
)


def test_stack_imports_match_baseline() -> None:
    assert django.VERSION[:2] == (5, 2)
    assert rest_framework.__version__.startswith("3.")
    assert drf_spectacular.__version__.startswith("0.")
    assert psycopg.__version__.startswith("3.")


def test_decimal_rounding_rejects_float_and_non_finite() -> None:
    assert round_money(Decimal("10.005")) == Decimal("10.01")
    assert round_qty(Decimal("3.1234567")) == Decimal("3.123457")
    with pytest.raises(TypeError):
        round_money(10.0)
    with pytest.raises(TypeError):
        round_qty(1.5)
    with pytest.raises(ValueError):
        round_money(Decimal("NaN"))
    with pytest.raises(ValueError):
        round_qty(Decimal("Infinity"))


def test_payload_hash_handles_scale_zero_and_invalid_inputs() -> None:
    uid = uuid4()
    h1 = hash_payload({"b": Decimal("10.00"), "a": uid})
    h2 = hash_payload({"a": uid, "b": Decimal("10.0")})
    h3 = hash_payload({"a": uid, "b": Decimal("10.01")})
    assert h1 == h2
    assert h1 != h3

    assert hash_payload({"v": Decimal("-0.00")}) == hash_payload({"v": Decimal(0)})
    assert hash_payload({"q": Decimal("10.0000001")}) != hash_payload({"q": Decimal("10.0000004")})

    high_prec_a = Decimal("123456789012345678901234567890.0001")
    high_prec_b = Decimal("123456789012345678901234567890.0002")
    assert hash_payload({"v": high_prec_a}) != hash_payload({"v": high_prec_b})

    with pytest.raises(TypeError):
        hash_payload({"amount": 10.5})
    with pytest.raises(ValueError):
        hash_payload({"amount": Decimal("NaN")})
    with pytest.raises(ValueError, match="exponent out of supported range"):
        hash_payload({"amount": Decimal("1E+10000000")})
    with pytest.raises(ValueError, match="exponent out of supported range"):
        hash_payload({"amount": Decimal("1E-10000000")})
    with pytest.raises(TypeError, match="hash payload dict keys must be str"):
        hash_payload({1: "value"})  # type: ignore[dict-item]
    with pytest.raises(TypeError, match="hash payload dict keys must be str"):
        hash_payload({1: "a", "1": "b"})  # type: ignore[dict-item]


def test_compute_receipt_value_rejects_zero_and_sub_paise() -> None:
    qty, value = compute_receipt_value(Decimal("2.5"), Decimal("10.00"))
    assert qty == Decimal("2.500000")
    assert value == Decimal("25.00")
    with pytest.raises(ValueError, match="receipt value must be positive"):
        compute_receipt_value(Decimal(1), Decimal(0))
    with pytest.raises(ValueError, match="receipt value must be positive"):
        compute_receipt_value(Decimal(1), Decimal("0.004"))


def test_set_tenant_context_requires_uuid() -> None:
    cur = MagicMock()
    uid = uuid4()
    with pytest.raises(TypeError):
        set_tenant_context(cur, str(uid))  # type: ignore[arg-type]
    set_tenant_context(cur, uid)
    cur.execute.assert_called_once_with(
        "SELECT set_config('app.organization_id', %s, true)",
        (str(uid),),
    )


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
