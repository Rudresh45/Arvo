# 0002_access_rls_and_constraints.py - Adds composite FKs, forced RLS, and append-only audit log trigger.
from django.db import migrations

FORWARD_SQL = """
ALTER TABLE role_permissions
    ADD CONSTRAINT role_permissions_org_role_fk
    FOREIGN KEY (organization_id, role_id)
    REFERENCES roles (organization_id, id);

ALTER TABLE user_roles
    ADD CONSTRAINT user_roles_org_membership_fk
    FOREIGN KEY (organization_id, membership_id)
    REFERENCES memberships (organization_id, id);

ALTER TABLE user_roles
    ADD CONSTRAINT user_roles_org_role_fk
    FOREIGN KEY (organization_id, role_id)
    REFERENCES roles (organization_id, id);

ALTER TABLE user_roles
    ADD CONSTRAINT user_roles_org_branch_fk
    FOREIGN KEY (organization_id, branch_id)
    REFERENCES branches (organization_id, id);

ALTER TABLE user_roles
    ADD CONSTRAINT user_roles_org_warehouse_fk
    FOREIGN KEY (organization_id, warehouse_id)
    REFERENCES warehouses (organization_id, id);

ALTER TABLE user_roles
    ADD CONSTRAINT user_roles_org_granted_by_fk
    FOREIGN KEY (organization_id, granted_by_id)
    REFERENCES memberships (organization_id, id);

ALTER TABLE audit_logs
    ADD CONSTRAINT audit_logs_org_actor_membership_fk
    FOREIGN KEY (organization_id, actor_membership_id)
    REFERENCES memberships (organization_id, id);

CREATE OR REPLACE FUNCTION reject_audit_log_mutation()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog
AS $$
BEGIN
    RAISE EXCEPTION 'immutable_audit_log';
END;
$$;

CREATE TRIGGER audit_logs_immutable
    BEFORE UPDATE OR DELETE ON audit_logs
    FOR EACH ROW EXECUTE FUNCTION reject_audit_log_mutation();

ALTER TABLE roles ENABLE ROW LEVEL SECURITY;
ALTER TABLE roles FORCE ROW LEVEL SECURITY;
ALTER TABLE role_permissions ENABLE ROW LEVEL SECURITY;
ALTER TABLE role_permissions FORCE ROW LEVEL SECURITY;
ALTER TABLE user_roles ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_roles FORCE ROW LEVEL SECURITY;
ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_logs FORCE ROW LEVEL SECURITY;

CREATE POLICY roles_tenant_isolation ON roles
    FOR ALL TO PUBLIC
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);

CREATE POLICY role_permissions_tenant_isolation ON role_permissions
    FOR ALL TO PUBLIC
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);

CREATE POLICY user_roles_tenant_isolation ON user_roles
    FOR ALL TO PUBLIC
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);

CREATE POLICY audit_logs_tenant_isolation ON audit_logs
    FOR ALL TO PUBLIC
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);
"""

REVERSE_SQL = """
DROP POLICY IF EXISTS audit_logs_tenant_isolation ON audit_logs;
DROP POLICY IF EXISTS user_roles_tenant_isolation ON user_roles;
DROP POLICY IF EXISTS role_permissions_tenant_isolation ON role_permissions;
DROP POLICY IF EXISTS roles_tenant_isolation ON roles;

ALTER TABLE audit_logs NO FORCE ROW LEVEL SECURITY;
ALTER TABLE audit_logs DISABLE ROW LEVEL SECURITY;
ALTER TABLE user_roles NO FORCE ROW LEVEL SECURITY;
ALTER TABLE user_roles DISABLE ROW LEVEL SECURITY;
ALTER TABLE role_permissions NO FORCE ROW LEVEL SECURITY;
ALTER TABLE role_permissions DISABLE ROW LEVEL SECURITY;
ALTER TABLE roles NO FORCE ROW LEVEL SECURITY;
ALTER TABLE roles DISABLE ROW LEVEL SECURITY;

DROP TRIGGER IF EXISTS audit_logs_immutable ON audit_logs;
DROP FUNCTION IF EXISTS reject_audit_log_mutation();

ALTER TABLE audit_logs DROP CONSTRAINT IF EXISTS audit_logs_org_actor_membership_fk;
ALTER TABLE user_roles DROP CONSTRAINT IF EXISTS user_roles_org_granted_by_fk;
ALTER TABLE user_roles DROP CONSTRAINT IF EXISTS user_roles_org_warehouse_fk;
ALTER TABLE user_roles DROP CONSTRAINT IF EXISTS user_roles_org_branch_fk;
ALTER TABLE user_roles DROP CONSTRAINT IF EXISTS user_roles_org_role_fk;
ALTER TABLE user_roles DROP CONSTRAINT IF EXISTS user_roles_org_membership_fk;
ALTER TABLE role_permissions DROP CONSTRAINT IF EXISTS role_permissions_org_role_fk;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("access", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
