# decimal_utils.py - Validates finite Decimal inputs across inventory, finance, and masters services.
from decimal import Decimal


def require_decimal(value: object, name: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, Decimal):
        raise TypeError(f"{name} must be Decimal")
    if not value.is_finite():
        raise ValueError(f"{name} must be finite")
    return value
