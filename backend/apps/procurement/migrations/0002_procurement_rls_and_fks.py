# 0002_procurement_rls_and_fks.py - Adds composite tenant FKs and forced fail-closed RLS across procurement tables.
from django.db import migrations

from common.db.rls_sql import build_tenant_rls_sql

FORWARD_SQL, REVERSE_SQL = build_tenant_rls_sql(
    tables=(
        "purchase_requisitions",
        "purchase_requisition_items",
        "purchase_orders",
        "purchase_order_items",
        "goods_receipts",
        "goods_receipt_items",
        "purchase_returns",
        "purchase_return_items",
    ),
    composite_fks=(
        ("purchase_requisitions", "preq_org_wh_fk", "warehouse_id", "warehouses"),
        ("purchase_requisitions", "preq_org_req_fk", "requested_by_id", "memberships"),
        ("purchase_requisition_items", "preqi_org_req_fk", "requisition_id", "purchase_requisitions"),
        ("purchase_requisition_items", "preqi_org_var_fk", "variant_id", "product_variants"),
        ("purchase_orders", "po_org_br_fk", "branch_id", "branches"),
        ("purchase_orders", "po_org_supp_fk", "supplier_id", "suppliers"),
        ("purchase_orders", "po_org_preq_fk", "requisition_id", "purchase_requisitions"),
        ("purchase_orders", "po_org_cfg_fk", "configuration_id", "configuration_versions"),
        ("purchase_order_items", "poi_org_po_fk", "purchase_order_id", "purchase_orders"),
        ("purchase_order_items", "poi_org_preqi_fk", "requisition_item_id", "purchase_requisition_items"),
        ("purchase_order_items", "poi_org_wh_fk", "destination_warehouse_id", "warehouses"),
        ("purchase_order_items", "poi_org_var_fk", "variant_id", "product_variants"),
        ("goods_receipts", "grn_org_po_fk", "purchase_order_id", "purchase_orders"),
        ("goods_receipts", "grn_org_wh_fk", "warehouse_id", "warehouses"),
        ("goods_receipt_items", "grni_org_grn_fk", "goods_receipt_id", "goods_receipts"),
        ("goods_receipt_items", "grni_org_poi_fk", "purchase_order_item_id", "purchase_order_items"),
        ("goods_receipt_items", "grni_org_var_fk", "variant_id", "product_variants"),
        ("purchase_returns", "pret_org_supp_fk", "supplier_id", "suppliers"),
        ("purchase_returns", "pret_org_grn_fk", "goods_receipt_id", "goods_receipts"),
        ("purchase_returns", "pret_org_wh_fk", "warehouse_id", "warehouses"),
        ("purchase_return_items", "preti_org_ret_fk", "purchase_return_id", "purchase_returns"),
        ("purchase_return_items", "preti_org_grni_fk", "goods_receipt_item_id", "goods_receipt_items"),
    ),
)


class Migration(migrations.Migration):
    dependencies = [
        ("procurement", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
