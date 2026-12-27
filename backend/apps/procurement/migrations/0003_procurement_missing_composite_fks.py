# 0003_procurement_missing_composite_fks.py - Adds remaining 17 composite tenant foreign keys on procurement tables.
from django.db import migrations

FKS = (
    ("purchase_requisitions", "preq_org_br_fk", "branch_id", "branches"),
    ("purchase_requisitions", "preq_org_cfg_fk", "configuration_id", "configuration_versions"),
    ("purchase_requisitions", "preq_org_creator_fk", "created_by_id", "memberships"),
    ("purchase_requisitions", "preq_org_approver_fk", "approved_by_id", "memberships"),
    ("purchase_requisition_items", "preqi_org_uom_fk", "uom_id", "units_of_measure"),
    ("purchase_orders", "po_org_creator_fk", "created_by_id", "memberships"),
    ("purchase_orders", "po_org_approver_fk", "approved_by_id", "memberships"),
    ("purchase_order_items", "poi_org_uom_fk", "uom_id", "units_of_measure"),
    ("goods_receipts", "grn_org_br_fk", "branch_id", "branches"),
    ("goods_receipts", "grn_org_cfg_fk", "configuration_id", "configuration_versions"),
    ("goods_receipts", "grn_org_creator_fk", "created_by_id", "memberships"),
    ("goods_receipts", "grn_org_approver_fk", "approved_by_id", "memberships"),
    ("purchase_returns", "pret_org_br_fk", "branch_id", "branches"),
    ("purchase_returns", "pret_org_cfg_fk", "configuration_id", "configuration_versions"),
    ("purchase_returns", "pret_org_creator_fk", "created_by_id", "memberships"),
    ("purchase_returns", "pret_org_approver_fk", "approved_by_id", "memberships"),
    ("purchase_return_items", "preti_org_var_fk", "variant_id", "product_variants"),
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
        ("procurement", "0002_procurement_rls_and_fks"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
