# services.py - Provides Decimal moving-average costing and stock availability checks.
from decimal import ROUND_HALF_UP, Decimal

MONEY_QUANT = Decimal("0.01")
QTY_QUANT = Decimal("0.000001")


def _require_decimal(value: object, name: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, Decimal):
        raise TypeError(f"{name} must be Decimal")
    if not value.is_finite():
        raise ValueError(f"{name} must be finite")
    return value


def compute_moving_average(
    *,
    on_hand: Decimal,
    inventory_value: Decimal,
    qty_delta: Decimal,
    value_delta: Decimal,
) -> tuple[Decimal, Decimal, Decimal]:
    new_qty = (_require_decimal(on_hand, "on_hand") + _require_decimal(qty_delta, "qty_delta")).quantize(
        QTY_QUANT, rounding=ROUND_HALF_UP
    )
    new_val = (
        _require_decimal(inventory_value, "inventory_value") + _require_decimal(value_delta, "value_delta")
    ).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)
    if new_qty < 0:
        raise ValueError("negative stock is forbidden in V1")
    if new_qty == 0:
        return Decimal("0.000000"), Decimal("0.00"), Decimal("0.00")
    if new_val < 0:
        raise ValueError("inventory value cannot be negative")
    avg_cost = (new_val / new_qty).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)
    return new_qty, new_val, avg_cost


def ensure_available_stock(*, on_hand: Decimal, reserved: Decimal, requested: Decimal) -> None:
    oh = _require_decimal(on_hand, "on_hand")
    res = _require_decimal(reserved, "reserved")
    req = _require_decimal(requested, "requested")
    if req <= 0:
        raise ValueError("requested qty must be positive")
    if oh - res < req:
        raise ValueError("insufficient available stock")
