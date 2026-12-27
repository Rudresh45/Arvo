# services.py - Provides effective-dated tax rate lookup and locked document number allocation.
from datetime import date
from uuid import UUID

from django.db.models import Q

from apps.taxation.models import DocumentSequence, TaxRate


def lookup_effective_tax_rate(
    *,
    organization_id: UUID,
    tax_code_id: UUID,
    component: str,
    on_date: date,
) -> TaxRate | None:
    return (
        TaxRate.objects.filter(
            organization_id=organization_id,
            tax_code_id=tax_code_id,
            component=component,
            effective_from__lte=on_date,
        )
        .filter(Q(effective_to__isnull=True) | Q(effective_to__gte=on_date))
        .order_by("-effective_from")
        .first()
    )


def allocate_next_document_number(*, organization_id: UUID, sequence_id: UUID) -> str:
    seq = (
        DocumentSequence.objects.select_for_update()
        .filter(organization_id=organization_id, pk=sequence_id, is_active=True)
        .first()
    )
    if seq is None:
        raise ValueError("active document sequence not found")
    assigned = seq.next_number
    seq.next_number = assigned + 1
    seq.save(update_fields=["next_number", "updated_at"])
    return f"{seq.prefix}{assigned:06d}"
