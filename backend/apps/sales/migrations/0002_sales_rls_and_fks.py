# 0002_sales_rls_and_fks.py - Adds composite tenant FKs and forced fail-closed RLS across sales tables.
from django.db import migrations

from common.db.rls_sql import build_tenant_rls_sql

FORWARD_SQL, REVERSE_SQL = build_tenant_rls_sql(
    tables=(
        "quotations",
        "quotation_items",
        "sales_orders",
        "sales_order_items",
        "stock_reservations",
        "deliveries",
        "delivery_items",
        "sales_returns",
        "sales_return_items",
    ),
    composite_fks=(
        ("quotations", "quot_org_br_fk", "branch_id", "branches"),
        ("quotations", "quot_org_cust_fk", "customer_id", "customers"),
        ("quotations", "quot_org_plist_fk", "price_list_id", "price_lists"),
        ("quotations", "quot_org_cfg_fk", "configuration_id", "configuration_versions"),
        ("quotation_items", "quoti_org_q_fk", "quotation_id", "quotations"),
        ("quotation_items", "quoti_org_var_fk", "variant_id", "product_variants"),
        ("sales_orders", "so_org_br_fk", "branch_id", "branches"),
        ("sales_orders", "so_org_cust_fk", "customer_id", "customers"),
        ("sales_orders", "so_org_q_fk", "quotation_id", "quotations"),
        ("sales_orders", "so_org_cfg_fk", "configuration_id", "configuration_versions"),
        ("sales_order_items", "soi_org_so_fk", "sales_order_id", "sales_orders"),
        ("sales_order_items", "soi_org_qi_fk", "quotation_item_id", "quotation_items"),
        ("sales_order_items", "soi_org_wh_fk", "fulfillment_warehouse_id", "warehouses"),
        ("sales_order_items", "soi_org_var_fk", "variant_id", "product_variants"),
        ("stock_reservations", "sres_org_soi_fk", "sales_order_item_id", "sales_order_items"),
        ("stock_reservations", "sres_org_wh_fk", "warehouse_id", "warehouses"),
        ("stock_reservations", "sres_org_var_fk", "variant_id", "product_variants"),
        ("deliveries", "del_org_so_fk", "sales_order_id", "sales_orders"),
        ("deliveries", "del_org_wh_fk", "warehouse_id", "warehouses"),
        ("delivery_items", "deli_org_del_fk", "delivery_id", "deliveries"),
        ("delivery_items", "deli_org_soi_fk", "sales_order_item_id", "sales_order_items"),
        ("delivery_items", "deli_org_res_fk", "reservation_id", "stock_reservations"),
        ("sales_returns", "sret_org_cust_fk", "customer_id", "customers"),
        ("sales_returns", "sret_org_del_fk", "delivery_id", "deliveries"),
        ("sales_returns", "sret_org_wh_fk", "warehouse_id", "warehouses"),
        ("sales_return_items", "sreti_org_ret_fk", "sales_return_id", "sales_returns"),
        ("sales_return_items", "sreti_org_deli_fk", "delivery_item_id", "delivery_items"),
    ),
)


class Migration(migrations.Migration):
    dependencies = [
        ("sales", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
