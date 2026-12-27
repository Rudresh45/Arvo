# posting_spike.py - Implements disposable Decimal validation and atomic posting spike helpers.
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Any
from uuid import UUID, uuid4

from psycopg import errors

MONEY_QUANT = Decimal("0.01")
QTY_QUANT = Decimal("0.000001")
REVERSAL_UNIQUE_CONSTRAINTS = frozenset(
    {"stock_movements_unique_reversal", "journal_entries_unique_reversal"}
)


class SpikeError(Exception):
    pass


class IdempotencyConflictError(SpikeError):
    pass


class InsufficientStockError(SpikeError):
    pass


class ClosedPeriodError(SpikeError):
    pass


class UnbalancedJournalError(SpikeError):
    pass


class NotFoundError(SpikeError):
    pass


class AlreadyReversedError(SpikeError):
    pass


class SimulatedFaultError(SpikeError):
    pass


@dataclass(frozen=True)
class JournalLineDraft:
    account_code: str
    debit: Decimal = Decimal("0.00")
    credit: Decimal = Decimal("0.00")


@dataclass(frozen=True)
class ReceiptCommand:
    organization_id: UUID
    actor_id: UUID
    fiscal_period_id: UUID
    warehouse_id: UUID
    variant_id: UUID
    qty: Decimal
    unit_cost: Decimal
    idempotency_key: str


@dataclass(frozen=True)
class PostingOutcome:
    posting_id: UUID
    journal_entry_id: UUID
    movement_id: UUID
    value: Decimal
    replayed: bool


def require_decimal(value: Any, name: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, Decimal):
        raise TypeError(f"{name} must be Decimal, got {type(value).__name__}")
    if not value.is_finite():
        raise ValueError(f"{name} must be finite")
    return value


def round_money(value: Decimal) -> Decimal:
    return require_decimal(value, "money").quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)


def round_qty(value: Decimal) -> Decimal:
    return require_decimal(value, "qty").quantize(QTY_QUANT, rounding=ROUND_HALF_UP)


def _format_canonical_decimal(value: Decimal) -> str:
    checked = require_decimal(value, "decimal")
    if checked == 0:
        return "0"
    exponent = checked.as_tuple().exponent
    if abs(checked.adjusted()) > 100 or (isinstance(exponent, int) and abs(exponent) > 100):
        raise ValueError("decimal exponent out of supported range")
    formatted = format(checked, "f")
    if "." in formatted:
        formatted = formatted.rstrip("0").rstrip(".")
    return formatted


def _normalize_for_hash(value: Any) -> Any:
    if isinstance(value, float):
        raise TypeError("float is forbidden in financial command payloads")
    if isinstance(value, Decimal):
        return _format_canonical_decimal(value)
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, dict):
        for k in value:
            if not isinstance(k, str):
                raise TypeError(f"hash payload dict keys must be str, got {type(k).__name__}")
        return {k: _normalize_for_hash(value[k]) for k in sorted(value)}
    if isinstance(value, (list, tuple)):
        return [_normalize_for_hash(item) for item in value]
    return value


def hash_payload(payload: dict[str, Any]) -> str:
    canonical = json.dumps(_normalize_for_hash(payload), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def validate_journal_lines(lines: tuple[JournalLineDraft, ...]) -> tuple[Decimal, Decimal]:
    if len(lines) < 2:
        raise UnbalancedJournalError("journal requires at least two lines")
    total_dr = Decimal("0.00")
    total_cr = Decimal("0.00")
    for line in lines:
        dr = require_decimal(line.debit, "debit")
        cr = require_decimal(line.credit, "credit")
        if dr < 0 or cr < 0:
            raise UnbalancedJournalError("line amounts must be non-negative")
        if (dr > 0 and cr > 0) or (dr == 0 and cr == 0):
            raise UnbalancedJournalError("line must have exactly one positive side")
        total_dr += dr
        total_cr += cr
    if total_dr != total_cr:
        raise UnbalancedJournalError(f"unbalanced journal dr={total_dr} cr={total_cr}")
    return total_dr, total_cr


def set_tenant_context(cur: Any, organization_id: UUID) -> None:
    if not isinstance(organization_id, UUID):
        raise TypeError("organization_id must be a UUID instance")
    cur.execute("SELECT set_config('app.organization_id', %s, true)", (str(organization_id),))


def _claim_idempotency(
    cur: Any,
    organization_id: UUID,
    operation: str,
    actor_id: UUID,
    idem_key: str,
    request_hash: str,
) -> dict[str, Any] | None:
    cur.execute(
        """
        INSERT INTO spike_post.idempotency_keys
            (id, organization_id, operation, actor_id, idem_key, request_hash)
        VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (organization_id, operation, actor_id, idem_key) DO NOTHING
        """,
        (uuid4(), organization_id, operation, actor_id, idem_key, request_hash),
    )
    cur.execute(
        """
        SELECT request_hash, result_payload
        FROM spike_post.idempotency_keys
        WHERE organization_id = %s AND operation = %s AND actor_id = %s AND idem_key = %s
        FOR UPDATE
        """,
        (organization_id, operation, actor_id, idem_key),
    )
    stored_hash, stored_result = cur.fetchone()
    if stored_hash != request_hash:
        raise IdempotencyConflictError("idempotency key reused with different payload")
    return stored_result


def _lock_open_period(cur: Any, organization_id: UUID, fiscal_period_id: UUID) -> None:
    cur.execute(
        """
        SELECT status
        FROM spike_post.fiscal_periods
        WHERE organization_id = %s AND id = %s
        FOR UPDATE
        """,
        (organization_id, fiscal_period_id),
    )
    row = cur.fetchone()
    if row is None or row[0] != "OPEN":
        raise ClosedPeriodError("fiscal period is not open")


def _lock_stock_balance(
    cur: Any,
    organization_id: UUID,
    warehouse_id: UUID,
    variant_id: UUID,
) -> tuple[Decimal, Decimal, Decimal]:
    cur.execute(
        """
        INSERT INTO spike_post.stock_balances
            (id, organization_id, warehouse_id, variant_id, on_hand, reserved, inventory_value)
        VALUES (%s, %s, %s, %s, 0, 0, 0)
        ON CONFLICT (organization_id, warehouse_id, variant_id) DO NOTHING
        """,
        (uuid4(), organization_id, warehouse_id, variant_id),
    )
    cur.execute(
        """
        SELECT on_hand, reserved, inventory_value
        FROM spike_post.stock_balances
        WHERE organization_id = %s AND warehouse_id = %s AND variant_id = %s
        FOR UPDATE
        """,
        (organization_id, warehouse_id, variant_id),
    )
    return cur.fetchone()


def reserve_stock(
    conn: Any,
    organization_id: UUID,
    warehouse_id: UUID,
    variant_id: UUID,
    qty: Decimal,
) -> Decimal:
    requested = round_qty(qty)
    if requested <= 0:
        raise ValueError("reserve qty must be positive")
    with conn.transaction(), conn.cursor() as cur:
        set_tenant_context(cur, organization_id)
        on_hand, reserved, _ = _lock_stock_balance(cur, organization_id, warehouse_id, variant_id)
        if on_hand - reserved < requested:
            raise InsufficientStockError("insufficient available stock")
        new_reserved = reserved + requested
        cur.execute(
            """
            UPDATE spike_post.stock_balances
            SET reserved = %s
            WHERE organization_id = %s AND warehouse_id = %s AND variant_id = %s
            """,
            (new_reserved, organization_id, warehouse_id, variant_id),
        )
        return new_reserved


def compute_receipt_value(qty: Decimal, unit_cost: Decimal) -> tuple[Decimal, Decimal]:
    raw_qty = require_decimal(qty, "qty")
    raw_cost = require_decimal(unit_cost, "unit_cost")
    rounded_qty = round_qty(raw_qty)
    if rounded_qty <= 0 or raw_cost < 0:
        raise ValueError("invalid receipt quantity or unit cost")
    value = round_money(rounded_qty * raw_cost)
    if value <= 0:
        raise ValueError("receipt value must be positive")
    return rounded_qty, value


def post_receipt(
    conn: Any,
    cmd: ReceiptCommand,
    fail_before_outbox: bool = False,
) -> PostingOutcome:
    qty, value = compute_receipt_value(cmd.qty, cmd.unit_cost)
    lines = (
        JournalLineDraft(account_code="INVENTORY_SYNTH", debit=value),
        JournalLineDraft(account_code="GRNI_SYNTH", credit=value),
    )
    validate_journal_lines(lines)
    request_hash = hash_payload(
        {
            "organization_id": cmd.organization_id,
            "fiscal_period_id": cmd.fiscal_period_id,
            "warehouse_id": cmd.warehouse_id,
            "variant_id": cmd.variant_id,
            "qty": cmd.qty,
            "unit_cost": cmd.unit_cost,
        }
    )
    with conn.transaction(), conn.cursor() as cur:
        set_tenant_context(cur, cmd.organization_id)
        replayed = _claim_idempotency(
            cur, cmd.organization_id, "RECEIPT_POST", cmd.actor_id, cmd.idempotency_key, request_hash
        )
        if replayed is not None:
            return PostingOutcome(
                posting_id=UUID(replayed["posting_id"]),
                journal_entry_id=UUID(replayed["journal_entry_id"]),
                movement_id=UUID(replayed["movement_id"]),
                value=Decimal(replayed["value"]),
                replayed=True,
            )
        _lock_open_period(cur, cmd.organization_id, cmd.fiscal_period_id)
        on_hand, _, inv_value = _lock_stock_balance(
            cur, cmd.organization_id, cmd.warehouse_id, cmd.variant_id
        )
        posting_id = uuid4()
        movement_id = uuid4()
        entry_id = uuid4()
        cur.execute(
            """
            INSERT INTO spike_post.stock_movements
                (id, organization_id, posting_id, warehouse_id, variant_id, qty_delta, value_delta)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (movement_id, cmd.organization_id, posting_id, cmd.warehouse_id, cmd.variant_id, qty, value),
        )
        cur.execute(
            """
            UPDATE spike_post.stock_balances
            SET on_hand = %s, inventory_value = %s
            WHERE organization_id = %s AND warehouse_id = %s AND variant_id = %s
            """,
            (on_hand + qty, inv_value + value, cmd.organization_id, cmd.warehouse_id, cmd.variant_id),
        )
        cur.execute(
            """
            INSERT INTO spike_post.journal_entries
                (id, organization_id, fiscal_period_id, posting_id, description, status)
            VALUES (%s, %s, %s, %s, %s, 'DRAFT')
            """,
            (entry_id, cmd.organization_id, cmd.fiscal_period_id, posting_id, "synthetic receipt"),
        )
        for idx, line in enumerate(lines, start=1):
            cur.execute(
                """
                INSERT INTO spike_post.journal_entry_lines
                    (id, organization_id, journal_entry_id, line_no, account_code, debit, credit)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (uuid4(), cmd.organization_id, entry_id, idx, line.account_code, line.debit, line.credit),
            )
        cur.execute(
            """
            UPDATE spike_post.journal_entries
            SET status = 'POSTED'
            WHERE organization_id = %s AND id = %s
            """,
            (cmd.organization_id, entry_id),
        )
        if fail_before_outbox:
            raise SimulatedFaultError("injected fault before outbox")
        result = {
            "posting_id": str(posting_id),
            "journal_entry_id": str(entry_id),
            "movement_id": str(movement_id),
            "value": format(value, "f"),
        }
        cur.execute(
            """
            INSERT INTO spike_post.outbox_events (id, organization_id, posting_id, event_type, payload)
            VALUES (%s, %s, %s, %s, %s::jsonb)
            """,
            (uuid4(), cmd.organization_id, posting_id, "stock.receipt.posted", json.dumps(result)),
        )
        cur.execute(
            """
            UPDATE spike_post.idempotency_keys
            SET posting_id = %s, result_payload = %s::jsonb
            WHERE organization_id = %s AND operation = 'RECEIPT_POST'
              AND actor_id = %s AND idem_key = %s
            """,
            (posting_id, json.dumps(result), cmd.organization_id, cmd.actor_id, cmd.idempotency_key),
        )
        return PostingOutcome(
            posting_id=posting_id,
            journal_entry_id=entry_id,
            movement_id=movement_id,
            value=value,
            replayed=False,
        )


def reverse_receipt(
    conn: Any,
    organization_id: UUID,
    actor_id: UUID,
    fiscal_period_id: UUID,
    original_posting_id: UUID,
    idempotency_key: str,
) -> PostingOutcome:
    request_hash = hash_payload(
        {
            "organization_id": organization_id,
            "fiscal_period_id": fiscal_period_id,
            "original_posting_id": original_posting_id,
        }
    )
    try:
        with conn.transaction(), conn.cursor() as cur:
            set_tenant_context(cur, organization_id)
            replayed = _claim_idempotency(
                cur, organization_id, "RECEIPT_REVERSE", actor_id, idempotency_key, request_hash
            )
            if replayed is not None:
                return PostingOutcome(
                    posting_id=UUID(replayed["posting_id"]),
                    journal_entry_id=UUID(replayed["journal_entry_id"]),
                    movement_id=UUID(replayed["movement_id"]),
                    value=Decimal(replayed["value"]),
                    replayed=True,
                )
            _lock_open_period(cur, organization_id, fiscal_period_id)
            cur.execute(
                """
                SELECT id, warehouse_id, variant_id, qty_delta, value_delta, reversal_of_id
                FROM spike_post.stock_movements
                WHERE organization_id = %s AND posting_id = %s
                """,
                (organization_id, original_posting_id),
            )
            mov_row = cur.fetchone()
            if mov_row is None:
                raise NotFoundError("original stock movement not found")
            orig_mov_id, warehouse_id, variant_id, qty_delta, value_delta, mov_reversal_of = mov_row
            if mov_reversal_of is not None:
                raise AlreadyReversedError("cannot reverse a reversal movement")
            cur.execute(
                """
                SELECT id, reversal_of_id FROM spike_post.journal_entries
                WHERE organization_id = %s AND posting_id = %s
                """,
                (organization_id, original_posting_id),
            )
            je_row = cur.fetchone()
            if je_row is None:
                raise NotFoundError("original journal entry not found")
            orig_je_id, je_reversal_of = je_row
            if je_reversal_of is not None:
                raise AlreadyReversedError("cannot reverse a reversal journal entry")
            cur.execute(
                """
                SELECT account_code, debit, credit
                FROM spike_post.journal_entry_lines
                WHERE organization_id = %s AND journal_entry_id = %s
                ORDER BY line_no
                """,
                (organization_id, orig_je_id),
            )
            orig_lines = cur.fetchall()
            on_hand, reserved, inv_value = _lock_stock_balance(
                cur, organization_id, warehouse_id, variant_id
            )
            cur.execute(
                """
                SELECT 1
                FROM spike_post.stock_movements
                WHERE organization_id = %s AND reversal_of_id = %s
                """,
                (organization_id, orig_mov_id),
            )
            if cur.fetchone() is not None:
                raise AlreadyReversedError("original receipt already reversed")
            if on_hand - reserved < qty_delta:
                raise InsufficientStockError("cannot reverse reserved or consumed stock")
            posting_id = uuid4()
            movement_id = uuid4()
            entry_id = uuid4()
            cur.execute(
                """
                INSERT INTO spike_post.stock_movements
                    (id, organization_id, posting_id, warehouse_id, variant_id,
                     qty_delta, value_delta, reversal_of_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    movement_id,
                    organization_id,
                    posting_id,
                    warehouse_id,
                    variant_id,
                    -qty_delta,
                    -value_delta,
                    orig_mov_id,
                ),
            )
            cur.execute(
                """
                UPDATE spike_post.stock_balances
                SET on_hand = %s, inventory_value = %s
                WHERE organization_id = %s AND warehouse_id = %s AND variant_id = %s
                """,
                (on_hand - qty_delta, inv_value - value_delta, organization_id, warehouse_id, variant_id),
            )
            cur.execute(
                """
                INSERT INTO spike_post.journal_entries
                    (id, organization_id, fiscal_period_id, posting_id, description, status, reversal_of_id)
                VALUES (%s, %s, %s, %s, %s, 'DRAFT', %s)
                """,
                (entry_id, organization_id, fiscal_period_id, posting_id, "synthetic receipt reversal", orig_je_id),
            )
            for idx, (account_code, debit, credit) in enumerate(orig_lines, start=1):
                cur.execute(
                    """
                    INSERT INTO spike_post.journal_entry_lines
                        (id, organization_id, journal_entry_id, line_no, account_code, debit, credit)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (uuid4(), organization_id, entry_id, idx, account_code, credit, debit),
                )
            cur.execute(
                """
                UPDATE spike_post.journal_entries
                SET status = 'POSTED'
                WHERE organization_id = %s AND id = %s
                """,
                (organization_id, entry_id),
            )
            result = {
                "posting_id": str(posting_id),
                "journal_entry_id": str(entry_id),
                "movement_id": str(movement_id),
                "value": format(value_delta, "f"),
            }
            cur.execute(
                """
                INSERT INTO spike_post.outbox_events (id, organization_id, posting_id, event_type, payload)
                VALUES (%s, %s, %s, %s, %s::jsonb)
                """,
                (uuid4(), organization_id, posting_id, "stock.receipt.reversed", json.dumps(result)),
            )
            cur.execute(
                """
                UPDATE spike_post.idempotency_keys
                SET posting_id = %s, result_payload = %s::jsonb
                WHERE organization_id = %s AND operation = 'RECEIPT_REVERSE'
                  AND actor_id = %s AND idem_key = %s
                """,
                (posting_id, json.dumps(result), organization_id, actor_id, idempotency_key),
            )
            return PostingOutcome(
                posting_id=posting_id,
                journal_entry_id=entry_id,
                movement_id=movement_id,
                value=value_delta,
                replayed=False,
            )
    except errors.UniqueViolation as exc:
        if exc.diag.constraint_name in REVERSAL_UNIQUE_CONSTRAINTS:
            raise AlreadyReversedError("original receipt already reversed") from exc
        raise


def close_period(conn: Any, organization_id: UUID, fiscal_period_id: UUID) -> None:
    with conn.transaction(), conn.cursor() as cur:
        set_tenant_context(cur, organization_id)
        cur.execute(
            """
            SELECT status FROM spike_post.fiscal_periods
            WHERE organization_id = %s AND id = %s
            FOR UPDATE
            """,
            (organization_id, fiscal_period_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ClosedPeriodError("fiscal period missing")
        if row[0] != "OPEN":
            raise ClosedPeriodError("fiscal period already closed")
        cur.execute(
            """
            UPDATE spike_post.fiscal_periods
            SET status = 'CLOSED'
            WHERE organization_id = %s AND id = %s
            """,
            (organization_id, fiscal_period_id),
        )
