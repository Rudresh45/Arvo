# test_billing_and_links.py - Verifies billing constraints, settlement helpers, and cross-module link models.
from decimal import Decimal

import pytest

from apps.documents.models import DocumentLink
from apps.finance.models import (
    BillMatch,
    CreditNoteItem,
    DocumentCharge,
    Invoice,
    InvoiceItem,
    OpenItem,
    OpenItemAdjustment,
    Payment,
    PaymentAllocation,
    PurchaseDebitNoteItem,
    SupplierBill,
    SupplierBillItem,
)
from apps.finance.services import compute_bill_match_variance, validate_allocation_amount
from apps.integrations.models import ExportJob, ImportMapping, ImportRow
from apps.posting.models import PostingSourceLink
from apps.taxation.models import DocumentTaxComponent


def test_billing_and_link_constraints() -> None:
    assert "inv_v1_inr_only" in {c.name for c in Invoice._meta.constraints}
    assert "inv_valid_status" in {c.name for c in Invoice._meta.constraints}
    assert "invi_valid_amounts" in {c.name for c in InvoiceItem._meta.constraints}
    assert "sbill_org_supp_inv_fy_uniq" in {c.name for c in SupplierBill._meta.constraints}
    assert "sbilli_valid_amounts" in {c.name for c in SupplierBillItem._meta.constraints}
    assert "bmatch_bill_grn_line_uniq" in {c.name for c in BillMatch._meta.constraints}
    assert "cni_valid_amounts" in {c.name for c in CreditNoteItem._meta.constraints}
    assert "pdni_valid_amounts" in {c.name for c in PurchaseDebitNoteItem._meta.constraints}
    assert "oi_direction_party_source_ck" in {c.name for c in OpenItem._meta.constraints}
    assert "pay_exactly_one_party" in {c.name for c in Payment._meta.constraints}
    assert "palloc_pos_amount" in {c.name for c in PaymentAllocation._meta.constraints}
    assert "oiadj_pos_amount" in {c.name for c in OpenItemAdjustment._meta.constraints}
    assert "dchg_non_neg_amounts" in {c.name for c in DocumentCharge._meta.constraints}
    assert "pslink_org_id_uniq" in {c.name for c in PostingSourceLink._meta.constraints}
    assert "dlink_org_id_uniq" in {c.name for c in DocumentLink._meta.constraints}
    assert "dtax_invi_comp_uniq" in {c.name for c in DocumentTaxComponent._meta.constraints}
    assert "imap_org_code_ver_uniq" in {c.name for c in ImportMapping._meta.constraints}
    assert "irow_org_batch_row_uniq" in {c.name for c in ImportRow._meta.constraints}
    assert "expj_org_id_uniq" in {c.name for c in ExportJob._meta.constraints}


def test_validate_allocation_amount() -> None:
    remaining = validate_allocation_amount(
        amount=Decimal("250.00"),
        unapplied_payment=Decimal("300.00"),
        outstanding_item=Decimal("500.00"),
    )
    assert remaining == Decimal("250.00")

    with pytest.raises(ValueError, match="positive"):
        validate_allocation_amount(
            amount=Decimal(0),
            unapplied_payment=Decimal("100.00"),
            outstanding_item=Decimal("100.00"),
        )
    with pytest.raises(ValueError, match="unapplied"):
        validate_allocation_amount(
            amount=Decimal("150.00"),
            unapplied_payment=Decimal("100.00"),
            outstanding_item=Decimal("200.00"),
        )
    with pytest.raises(ValueError, match="outstanding"):
        validate_allocation_amount(
            amount=Decimal("150.00"),
            unapplied_payment=Decimal("200.00"),
            outstanding_item=Decimal("100.00"),
        )
    with pytest.raises(TypeError, match="Decimal"):
        validate_allocation_amount(
            amount=10.0,  # type: ignore[arg-type]
            unapplied_payment=Decimal("100.00"),
            outstanding_item=Decimal("100.00"),
        )


def test_compute_bill_match_variance() -> None:
    assert (
        compute_bill_match_variance(
            recognized_receipt_value=Decimal("1000.00"),
            billed_net_value=Decimal("1025.50"),
        )
        == Decimal("25.50")
    )
    assert (
        compute_bill_match_variance(
            recognized_receipt_value=Decimal("1000.00"),
            billed_net_value=Decimal("980.00"),
        )
        == Decimal("-20.00")
    )
