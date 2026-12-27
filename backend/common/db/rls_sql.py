# rls_sql.py - Generates reversible PostgreSQL SQL for composite tenant FKs, RLS, and immutability triggers.
from collections.abc import Sequence


def build_tenant_rls_sql(
    *,
    tables: Sequence[str],
    composite_fks: Sequence[tuple[str, str, str, str]] = (),
    immutable_tables: Sequence[str] = (),
    trigger_fn_name: str = "reject_ledger_row_mutation",
) -> tuple[str, str]:
    forward_parts = [
        *(
            f"ALTER TABLE {tbl} ADD CONSTRAINT {name} "
            f"FOREIGN KEY (organization_id, {col}) REFERENCES {ref} (organization_id, id);"
            for tbl, name, col, ref in composite_fks
        ),
        *(
            f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;\n"
            f"ALTER TABLE {tbl} FORCE ROW LEVEL SECURITY;\n"
            f"CREATE POLICY {tbl}_tenant_isolation ON {tbl} FOR ALL TO PUBLIC "
            f"USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid) "
            f"WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);"
            for tbl in tables
        ),
    ]
    reverse_parts: list[str] = []
    if immutable_tables:
        forward_parts.append(
            f"CREATE OR REPLACE FUNCTION {trigger_fn_name}() RETURNS trigger "
            f"LANGUAGE plpgsql SET search_path = pg_catalog AS $$ BEGIN "
            f"RAISE EXCEPTION 'immutable_ledger_row'; END; $$;"
        )
        for tbl in immutable_tables:
            forward_parts.append(
                f"CREATE TRIGGER {tbl}_immutable BEFORE UPDATE OR DELETE ON {tbl} "
                f"FOR EACH ROW EXECUTE FUNCTION {trigger_fn_name}();"
            )
            reverse_parts.append(f"DROP TRIGGER IF EXISTS {tbl}_immutable ON {tbl};")
        reverse_parts.append(f"DROP FUNCTION IF EXISTS {trigger_fn_name}();")

    reverse_parts.extend(
        f"DROP POLICY IF EXISTS {tbl}_tenant_isolation ON {tbl};\n"
        f"ALTER TABLE {tbl} NO FORCE ROW LEVEL SECURITY;\n"
        f"ALTER TABLE {tbl} DISABLE ROW LEVEL SECURITY;"
        for tbl in reversed(tables)
    )
    reverse_parts.extend(
        f"ALTER TABLE {tbl} DROP CONSTRAINT IF EXISTS {name};"
        for tbl, name, _, _ in reversed(composite_fks)
    )
    return "\n".join(forward_parts), "\n".join(reverse_parts)
