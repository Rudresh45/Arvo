# 0003_sales_missing_composite_fks.py - Adds remaining 17 composite tenant foreign keys on sales tables.
from django.db import migrations

FKS = (
    ("quotations", "quot_org_creator_fk", "created_by_id", "memberships"),
    ("quotations", "quot_org_approver_fk", "approved_by_id", "memberships"),
    ("quotation_items", "quoti_org_uom_fk", "uom_id", "units_of_measure"),
    ("sales_orders", "so_org_creator_fk", "created_by_id", "memberships"),
    ("sales_orders", "so_org_approver_fk", "approved_by_id", "memberships"),
    ("sales_orders", "so_org_plist_fk", "price_list_id", "price_lists"),
    ("sales_order_items", "soi_org_uom_fk", "uom_id", "units_of_measure"),
    ("deliveries", "del_org_br_fk", "branch_id", "branches"),
    ("deliveries", "del_org_cfg_fk", "configuration_id", "configuration_versions"),
    ("deliveries", "del_org_creator_fk", "created_by_id", "memberships"),
    ("deliveries", "del_org_approver_fk", "approved_by_id", "memberships"),
    ("delivery_items", "deli_org_var_fk", "variant_id", "product_variants"),
    ("sales_returns", "sret_org_br_fk", "branch_id", "branches"),
    ("sales_returns", "sret_org_cfg_fk", "configuration_id", "configuration_versions"),
    ("sales_returns", "sret_org_creator_fk", "created_by_id", "memberships"),
    ("sales_returns", "sret_org_approver_fk", "approved_by_id", "memberships"),
    ("sales_return_items", "sreti_org_var_fk", "variant_id", "product_variants"),
)

FORWARD_SQL = "\n".join(
    f"ALTER TABLE {tbl} ADD CONSTRAINT {name} "
    f"FOREIGN KEY (organization_id, {col}) REFERENCES {ref} (organization_id, id);"
    for tbl, name, col, ref in FKS
)
REVERSE_SQL = "\n".join(
    f"ALTER TABLE {tbl} DROP CONSTRAINT IF EXISTS {name};"
    for tbl, name, _, _ in reversed(FKS)
)


class Migration(migrations.Migration):
    dependencies = [
        ("sales", "0002_sales_rls_and_fks"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
