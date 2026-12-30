# doc_lines.py - Enforces draft parent locking and server-side Decimal calculations for document lines.
from decimal import ROUND_HALF_UP, Decimal
from typing import Any
from uuid import UUID

from django.db.models import Sum

from apps.masters.services import convert_to_base_qty
from common.api.errors import ConflictError, NotFoundError, ValidationAppError

MONEY_QUANT = Decimal("0.01")


def lock_draft_parent(
    model_cls: Any,
    *,
    organization_id: UUID,
    parent_id: UUID,
    label: str,
) -> Any:
    parent = (
        model_cls.objects.select_for_update()
        .filter(organization_id=organization_id, pk=parent_id)
        .first()
    )
    if parent is None:
        raise NotFoundError(f"{label} not found.")
    if parent.status != "DRAFT":
        raise ConflictError(
            f"Only DRAFT {label} records can be modified (got {parent.status}).",
            error_code="invalid_document_state",
        )
    return parent


def compute_document_line_amounts(
    *,
    quantity: Decimal,
    uom_factor: Decimal,
    unit_price: Decimal,
    discount_amount: Decimal,
) -> dict[str, Decimal]:
    if unit_price < 0:
        raise ValidationAppError(
            "unit_price must be non-negative.",
            field_errors={"unit_price": ["Must be >= 0."]},
        )
    if discount_amount < 0:
        raise ValidationAppError(
            "discount_amount must be non-negative.",
            field_errors={"discount_amount": ["Must be >= 0."]},
        )
    try:
        base_qty = convert_to_base_qty(quantity, uom_factor)
    except (TypeError, ValueError) as exc:
        raise ValidationAppError(str(exc)) from exc
    gross = (quantity * unit_price).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)
    if discount_amount > gross:
        raise ValidationAppError(
            "Discount cannot exceed line gross amount.",
            field_errors={"discount_amount": ["Cannot exceed quantity * unit_price."]},
        )
    taxable_amount = (gross - discount_amount).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)
    tax_amount = Decimal("0.00")
    line_total = taxable_amount
    return {
        "base_qty": base_qty,
        "taxable_amount": taxable_amount,
        "tax_amount": tax_amount,
        "line_total": line_total,
    }


def recalculate_financial_header(header: Any, items_queryset: Any) -> None:
    totals = items_queryset.aggregate(
        discount_total=Sum("discount_amount"),
        taxable_total=Sum("taxable_amount"),
        tax_total=Sum("tax_amount"),
        line_total=Sum("line_total"),
    )
    discount_total = totals["discount_total"] or Decimal("0.00")
    taxable_total = totals["taxable_total"] or Decimal("0.00")
    tax_total = totals["tax_total"] or Decimal("0.00")
    header.discount_total = discount_total
    header.taxable_total = taxable_total
    header.tax_total = tax_total
    header.subtotal = taxable_total + discount_total
    header.grand_total = (
        taxable_total + tax_total + header.freight_total + header.round_off
    )
    header.save(
        update_fields=[
            "subtotal",
            "discount_total",
            "freight_total",
            "taxable_total",
            "tax_total",
            "grand_total",
            "updated_at",
        ]
    )


def create_financial_doc_line(
    serializer: Any,
    *,
    organization_id: UUID,
    header_model: Any,
    parent_field: str,
    label: str,
) -> Any:
    data = serializer.validated_data
    header = lock_draft_parent(
        header_model,
        organization_id=organization_id,
        parent_id=data[parent_field].id,
        label=label,
    )
    computed = compute_document_line_amounts(
        quantity=data["quantity"],
        uom_factor=data["uom_factor"],
        unit_price=data["unit_price"],
        discount_amount=data.get("discount_amount", Decimal("0.00")),
    )
    item = serializer.save(organization_id=organization_id, **computed)
    recalculate_financial_header(header, header.items.all())
    return item


def create_note_doc_line(
    serializer: Any,
    *,
    organization_id: UUID,
    header_model: Any,
    parent_field: str,
    label: str,
) -> Any:
    data = serializer.validated_data
    header = lock_draft_parent(
        header_model,
        organization_id=organization_id,
        parent_id=data[parent_field].id,
        label=label,
    )
    net_amount = data["net_amount"]
    if net_amount < 0:
        raise ValidationAppError("net_amount must be non-negative.")
    item = serializer.save(
        organization_id=organization_id,
        tax_amount=Decimal("0.00"),
        gross_amount=net_amount,
    )
    agg = header.items.aggregate(net=Sum("net_amount"), tax=Sum("tax_amount"), gross=Sum("gross_amount"))
    header.subtotal = agg["net"] or Decimal("0.00")
    header.taxable_total = header.subtotal
    header.tax_total = agg["tax"] or Decimal("0.00")
    header.grand_total = (agg["gross"] or Decimal("0.00")) + header.freight_total + header.round_off
    header.save(update_fields=["subtotal", "taxable_total", "tax_total", "grand_total", "updated_at"])
    return item
