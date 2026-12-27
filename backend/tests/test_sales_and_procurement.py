# test_sales_and_procurement.py - Verifies sales and procurement document constraints and composite keys.
from apps.procurement.models import (
    GoodsReceiptItem,
    PurchaseOrder,
    PurchaseOrderItem,
    PurchaseReturnItem,
)
from apps.sales.models import (
    DeliveryItem,
    QuotationItem,
    SalesOrder,
    SalesOrderItem,
    StockReservation,
)


def test_sales_and_procurement_document_constraints() -> None:
    assert "so_v1_inr_only" in {c.name for c in SalesOrder._meta.constraints}
    assert "quoti_valid_amounts" in {c.name for c in QuotationItem._meta.constraints}
    assert "soi_valid_amounts" in {c.name for c in SalesOrderItem._meta.constraints}
    assert "sres_valid_qtys" in {c.name for c in StockReservation._meta.constraints}
    assert "deli_positive_qty" in {c.name for c in DeliveryItem._meta.constraints}
    assert "po_v1_inr_only" in {c.name for c in PurchaseOrder._meta.constraints}
    assert "poi_valid_amounts" in {c.name for c in PurchaseOrderItem._meta.constraints}
    assert "grni_valid_qtys" in {c.name for c in GoodsReceiptItem._meta.constraints}
    assert "preti_positive_qty" in {c.name for c in PurchaseReturnItem._meta.constraints}
