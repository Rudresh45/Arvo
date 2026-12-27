# 0002_tenancy_rls_and_composite_fks.py - Adds composite tenant FKs and forced fail-closed RLS policies.
from django.db import migrations

FORWARD_SQL = """
ALTER TABLE warehouses
    ADD CONSTRAINT warehouses_org_branch_fk
    FOREIGN KEY (organization_id, branch_id)
    REFERENCES branches (organization_id, id);

ALTER TABLE invitations
    ADD CONSTRAINT invitations_org_invited_by_fk
    FOREIGN KEY (organization_id, invited_by_id)
    REFERENCES memberships (organization_id, id);

ALTER TABLE branches ENABLE ROW LEVEL SECURITY;
ALTER TABLE branches FORCE ROW LEVEL SECURITY;
ALTER TABLE warehouses ENABLE ROW LEVEL SECURITY;
ALTER TABLE warehouses FORCE ROW LEVEL SECURITY;
ALTER TABLE memberships ENABLE ROW LEVEL SECURITY;
ALTER TABLE memberships FORCE ROW LEVEL SECURITY;
ALTER TABLE invitations ENABLE ROW LEVEL SECURITY;
ALTER TABLE invitations FORCE ROW LEVEL SECURITY;

CREATE POLICY branches_tenant_isolation ON branches
    FOR ALL TO PUBLIC
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);

CREATE POLICY warehouses_tenant_isolation ON warehouses
    FOR ALL TO PUBLIC
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);

CREATE POLICY memberships_tenant_isolation ON memberships
    FOR ALL TO PUBLIC
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);

CREATE POLICY invitations_tenant_isolation ON invitations
    FOR ALL TO PUBLIC
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);
"""

REVERSE_SQL = """
DROP POLICY IF EXISTS invitations_tenant_isolation ON invitations;
DROP POLICY IF EXISTS memberships_tenant_isolation ON memberships;
DROP POLICY IF EXISTS warehouses_tenant_isolation ON warehouses;
DROP POLICY IF EXISTS branches_tenant_isolation ON branches;

ALTER TABLE invitations NO FORCE ROW LEVEL SECURITY;
ALTER TABLE invitations DISABLE ROW LEVEL SECURITY;
ALTER TABLE memberships NO FORCE ROW LEVEL SECURITY;
ALTER TABLE memberships DISABLE ROW LEVEL SECURITY;
ALTER TABLE warehouses NO FORCE ROW LEVEL SECURITY;
ALTER TABLE warehouses DISABLE ROW LEVEL SECURITY;
ALTER TABLE branches NO FORCE ROW LEVEL SECURITY;
ALTER TABLE branches DISABLE ROW LEVEL SECURITY;

ALTER TABLE invitations DROP CONSTRAINT IF EXISTS invitations_org_invited_by_fk;
ALTER TABLE warehouses DROP CONSTRAINT IF EXISTS warehouses_org_branch_fk;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("tenancy", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
