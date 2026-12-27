# 0002_masters_rls_and_fks.py - Adds composite tenant FKs and forced fail-closed RLS across masters tables.
from django.db import migrations

TABLES = (
    "units_of_measure",
    "price_lists",
    "product_categories",
    "products",
    "product_variants",
    "uom_conversions",
    "price_list_items",
    "customers",
    "customer_contacts",
    "customer_addresses",
    "suppliers",
    "supplier_contacts",
    "supplier_addresses",
    "supplier_products",
    "import_batches",
)

COMPOSITE_FKS = (
    ("product_categories", "cat_org_parent_fk", "parent_id", "product_categories"),
    ("products", "prod_org_cat_fk", "category_id", "product_categories"),
    ("product_variants", "var_org_prod_fk", "product_id", "products"),
    ("product_variants", "var_org_uom_fk", "base_uom_id", "units_of_measure"),
    ("uom_conversions", "uconv_org_var_fk", "variant_id", "product_variants"),
    ("uom_conversions", "uconv_org_from_fk", "from_uom_id", "units_of_measure"),
    ("uom_conversions", "uconv_org_to_fk", "to_uom_id", "units_of_measure"),
    ("price_list_items", "pli_org_list_fk", "price_list_id", "price_lists"),
    ("price_list_items", "pli_org_var_fk", "variant_id", "product_variants"),
    ("price_list_items", "pli_org_uom_fk", "uom_id", "units_of_measure"),
    ("customers", "cust_org_plist_fk", "price_list_id", "price_lists"),
    ("customer_contacts", "ccont_org_cust_fk", "customer_id", "customers"),
    ("customer_addresses", "caddr_org_cust_fk", "customer_id", "customers"),
    ("supplier_contacts", "scont_org_supp_fk", "supplier_id", "suppliers"),
    ("supplier_addresses", "saddr_org_supp_fk", "supplier_id", "suppliers"),
    ("supplier_products", "sprod_org_supp_fk", "supplier_id", "suppliers"),
    ("supplier_products", "sprod_org_var_fk", "variant_id", "product_variants"),
    ("supplier_products", "sprod_org_uom_fk", "purchase_uom_id", "units_of_measure"),
    ("import_batches", "imp_org_creator_fk", "created_by_id", "memberships"),
)

FORWARD_SQL = "\n".join(
    [
        *(
            f"ALTER TABLE {tbl} ADD CONSTRAINT {name} "
            f"FOREIGN KEY (organization_id, {col}) REFERENCES {ref} (organization_id, id);"
            for tbl, name, col, ref in COMPOSITE_FKS
        ),
        *(
            f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;\n"
            f"ALTER TABLE {tbl} FORCE ROW LEVEL SECURITY;\n"
            f"CREATE POLICY {tbl}_tenant_isolation ON {tbl} FOR ALL TO PUBLIC "
            f"USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid) "
            f"WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);"
            for tbl in TABLES
        ),
    ]
)

REVERSE_SQL = "\n".join(
    [
        *(
            f"DROP POLICY IF EXISTS {tbl}_tenant_isolation ON {tbl};\n"
            f"ALTER TABLE {tbl} NO FORCE ROW LEVEL SECURITY;\n"
            f"ALTER TABLE {tbl} DISABLE ROW LEVEL SECURITY;"
            for tbl in reversed(TABLES)
        ),
        *(
            f"ALTER TABLE {tbl} DROP CONSTRAINT IF EXISTS {name};"
            for tbl, name, _, _ in reversed(COMPOSITE_FKS)
        ),
    ]
)


class Migration(migrations.Migration):
    dependencies = [
        ("masters", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
