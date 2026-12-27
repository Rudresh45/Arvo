# test_masters.py - Verifies masters constraints, Decimal UOM conversion, cycle checks, and CSV staging.
from decimal import Decimal
from uuid import uuid4

import pytest

from apps.masters.models import (
    Customer,
    CustomerAddress,
    CustomerContact,
    PriceList,
    PriceListItem,
    Product,
    ProductCategory,
    ProductVariant,
    Supplier,
    SupplierProduct,
    UnitOfMeasure,
    UomConversion,
)
from apps.masters.services import (
    convert_to_base_qty,
    preview_csv_import,
    validate_category_parent,
)


def test_masters_composite_uniqueness_and_checks() -> None:
    assert {"uom_org_id_uniq", "uom_org_code_uniq", "uom_decimal_places_max_6"}.issubset(
        {c.name for c in UnitOfMeasure._meta.constraints}
    )
    assert {"price_lists_org_id_uniq", "price_lists_v1_inr_only", "price_lists_valid_dates"}.issubset(
        {c.name for c in PriceList._meta.constraints}
    )
    assert "categories_no_self_parent" in {c.name for c in ProductCategory._meta.constraints}
    assert "products_org_code_uniq" in {c.name for c in Product._meta.constraints}
    assert {"variants_org_sku_uniq", "variants_org_barcode_uniq"}.issubset(
        {c.name for c in ProductVariant._meta.constraints}
    )
    assert "uom_conv_factor_positive" in {c.name for c in UomConversion._meta.constraints}
    assert "price_list_items_uniq" in {c.name for c in PriceListItem._meta.constraints}
    assert {"customers_org_code_uniq", "customers_credit_limit_non_neg"}.issubset(
        {c.name for c in Customer._meta.constraints}
    )
    assert "customer_contacts_one_primary" in {c.name for c in CustomerContact._meta.constraints}
    assert "customer_addresses_one_default" in {c.name for c in CustomerAddress._meta.constraints}
    assert "suppliers_org_code_uniq" in {c.name for c in Supplier._meta.constraints}
    assert {"supplier_products_uniq", "supplier_products_min_qty_pos"}.issubset(
        {c.name for c in SupplierProduct._meta.constraints}
    )


def test_convert_to_base_qty_rejects_float_and_invalid_values() -> None:
    assert convert_to_base_qty(Decimal(3), Decimal(50)) == Decimal("150.000000")
    assert convert_to_base_qty(Decimal("1.5"), Decimal("0.333333")) == Decimal("0.500000")
    with pytest.raises(TypeError):
        convert_to_base_qty(3.0, Decimal(1))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="finite"):
        convert_to_base_qty(Decimal("NaN"), Decimal(1))
    with pytest.raises(ValueError, match="positive"):
        convert_to_base_qty(Decimal(0), Decimal(1))
    with pytest.raises(ValueError, match="positive"):
        convert_to_base_qty(Decimal(1), Decimal(-2))


def test_validate_category_parent_detects_cycle() -> None:
    root, child = uuid4(), uuid4()
    validate_category_parent(child, [root])
    with pytest.raises(ValueError, match="cycle"):
        validate_category_parent(root, [child, root])


def test_preview_csv_import_validates_headers_and_bad_rows() -> None:
    with pytest.raises(ValueError, match="missing required CSV columns: name"):
        preview_csv_import("code,phone\nC1,9999\n", required_columns=("code", "name"))

    valid, errors = preview_csv_import(
        "code,name,city\n C1 , Acme Traders , Bengaluru \n C2 , , Mysuru \n",
        required_columns=("code", "name"),
    )
    assert valid == [{"code": "C1", "name": "Acme Traders", "city": "Bengaluru"}]
    assert errors == [{"row": 3, "error": "missing values: name"}]
