# 0002_inventory_rls_and_fks.py - Adds composite FKs, forced RLS, and stock movement immutability trigger.
from django.db import migrations

from common.db.rls_sql import build_tenant_rls_sql

FORWARD_SQL, REVERSE_SQL = build_tenant_rls_sql(
    tables=(
        "stock_balances",
        "stock_movements",
        "stock_counts",
        "stock_count_items",
        "stock_transfers",
        "stock_transfer_items",
        "stock_adjustments",
        "stock_adjustment_items",
    ),
    composite_fks=(
        ("stock_balances", "sbal_org_wh_fk", "warehouse_id", "warehouses"),
        ("stock_balances", "sbal_org_var_fk", "variant_id", "product_variants"),
        ("stock_movements", "smov_org_wh_fk", "warehouse_id", "warehouses"),
        ("stock_movements", "smov_org_var_fk", "variant_id", "product_variants"),
        ("stock_movements", "smov_org_rev_fk", "reversal_of_id", "stock_movements"),
        ("stock_counts", "scnt_org_wh_fk", "warehouse_id", "warehouses"),
        ("stock_counts", "scnt_org_req_fk", "requested_by_id", "memberships"),
        ("stock_counts", "scnt_org_app_fk", "approved_by_id", "memberships"),
        ("stock_count_items", "scnti_org_cnt_fk", "count_id", "stock_counts"),
        ("stock_count_items", "scnti_org_var_fk", "variant_id", "product_variants"),
        ("stock_transfers", "strf_org_from_fk", "from_warehouse_id", "warehouses"),
        ("stock_transfers", "strf_org_to_fk", "to_warehouse_id", "warehouses"),
        ("stock_transfers", "strf_org_req_fk", "requested_by_id", "memberships"),
        ("stock_transfers", "strf_org_app_fk", "approved_by_id", "memberships"),
        ("stock_transfer_items", "strfi_org_trf_fk", "transfer_id", "stock_transfers"),
        ("stock_transfer_items", "strfi_org_var_fk", "variant_id", "product_variants"),
        ("stock_adjustments", "sadj_org_wh_fk", "warehouse_id", "warehouses"),
        ("stock_adjustments", "sadj_org_app_fk", "approved_by_id", "memberships"),
        ("stock_adjustment_items", "sadji_org_adj_fk", "adjustment_id", "stock_adjustments"),
        ("stock_adjustment_items", "sadji_org_var_fk", "variant_id", "product_variants"),
    ),
    immutable_tables=("stock_movements",),
    trigger_fn_name="reject_stock_movement_mutation",
)


class Migration(migrations.Migration):
    dependencies = [
        ("inventory", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
