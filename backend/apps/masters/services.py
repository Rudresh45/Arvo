# services.py - Provides Decimal UOM conversion, category cycle checks, and CSV preview staging.
import csv
import io
from collections.abc import Iterable
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID

QTY_QUANT = Decimal("0.000001")


def convert_to_base_qty(qty: Decimal, factor: Decimal) -> Decimal:
    if isinstance(qty, bool) or not isinstance(qty, Decimal):
        raise TypeError("qty must be a Decimal")
    if isinstance(factor, bool) or not isinstance(factor, Decimal):
        raise TypeError("factor must be a Decimal")
    if not qty.is_finite() or not factor.is_finite():
        raise ValueError("qty and factor must be finite")
    if qty <= 0 or factor <= 0:
        raise ValueError("qty and factor must be positive")
    return (qty * factor).quantize(QTY_QUANT, rounding=ROUND_HALF_UP)


def validate_category_parent(category_id: UUID, ancestor_ids: Iterable[UUID]) -> None:
    if category_id in ancestor_ids:
        raise ValueError("category parent assignment creates a cycle")


def preview_csv_import(
    raw_csv: str,
    *,
    required_columns: tuple[str, ...],
) -> tuple[list[dict[str, str]], list[dict[str, object]]]:
    reader = csv.DictReader(io.StringIO(raw_csv))
    fieldnames = tuple(name.strip() for name in (reader.fieldnames or []) if name)
    missing = [col for col in required_columns if col not in fieldnames]
    if missing:
        raise ValueError(f"missing required CSV columns: {', '.join(missing)}")

    valid_rows: list[dict[str, str]] = []
    errors: list[dict[str, object]] = []
    for row_number, raw_row in enumerate(reader, start=2):
        cleaned = {k.strip(): (v or "").strip() for k, v in raw_row.items() if k}
        empty_required = [col for col in required_columns if not cleaned.get(col)]
        if empty_required:
            errors.append(
                {
                    "row": row_number,
                    "error": f"missing values: {', '.join(empty_required)}",
                }
            )
            continue
        valid_rows.append(cleaned)
    return valid_rows, errors
