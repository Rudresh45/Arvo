# 0002_configuration_rls_and_fks.py - Adds composite tenant FKs and forced fail-closed RLS policies.
from django.db import migrations

FORWARD_SQL = """
ALTER TABLE configuration_versions
    ADD CONSTRAINT config_versions_org_prev_fk
    FOREIGN KEY (organization_id, previous_id)
    REFERENCES configuration_versions (organization_id, id);

ALTER TABLE configuration_versions
    ADD CONSTRAINT config_versions_org_activated_by_fk
    FOREIGN KEY (organization_id, activated_by_id)
    REFERENCES memberships (organization_id, id);

ALTER TABLE organization_modules
    ADD CONSTRAINT org_modules_org_cfg_fk
    FOREIGN KEY (organization_id, configuration_id)
    REFERENCES configuration_versions (organization_id, id);

ALTER TABLE custom_field_definitions
    ADD CONSTRAINT custom_fields_org_cfg_fk
    FOREIGN KEY (organization_id, configuration_id)
    REFERENCES configuration_versions (organization_id, id);

ALTER TABLE organization_settings
    ADD CONSTRAINT org_settings_org_active_cfg_fk
    FOREIGN KEY (organization_id, active_config_id)
    REFERENCES configuration_versions (organization_id, id);

ALTER TABLE organization_settings
    ADD CONSTRAINT org_settings_org_default_branch_fk
    FOREIGN KEY (organization_id, default_branch_id)
    REFERENCES branches (organization_id, id);

ALTER TABLE configuration_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE configuration_versions FORCE ROW LEVEL SECURITY;
ALTER TABLE organization_modules ENABLE ROW LEVEL SECURITY;
ALTER TABLE organization_modules FORCE ROW LEVEL SECURITY;
ALTER TABLE custom_field_definitions ENABLE ROW LEVEL SECURITY;
ALTER TABLE custom_field_definitions FORCE ROW LEVEL SECURITY;
ALTER TABLE organization_settings ENABLE ROW LEVEL SECURITY;
ALTER TABLE organization_settings FORCE ROW LEVEL SECURITY;

CREATE POLICY config_versions_tenant_isolation ON configuration_versions
    FOR ALL TO PUBLIC
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);

CREATE POLICY org_modules_tenant_isolation ON organization_modules
    FOR ALL TO PUBLIC
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);

CREATE POLICY custom_fields_tenant_isolation ON custom_field_definitions
    FOR ALL TO PUBLIC
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);

CREATE POLICY org_settings_tenant_isolation ON organization_settings
    FOR ALL TO PUBLIC
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);
"""

REVERSE_SQL = """
DROP POLICY IF EXISTS org_settings_tenant_isolation ON organization_settings;
DROP POLICY IF EXISTS custom_fields_tenant_isolation ON custom_field_definitions;
DROP POLICY IF EXISTS org_modules_tenant_isolation ON organization_modules;
DROP POLICY IF EXISTS config_versions_tenant_isolation ON configuration_versions;

ALTER TABLE organization_settings NO FORCE ROW LEVEL SECURITY;
ALTER TABLE organization_settings DISABLE ROW LEVEL SECURITY;
ALTER TABLE custom_field_definitions NO FORCE ROW LEVEL SECURITY;
ALTER TABLE custom_field_definitions DISABLE ROW LEVEL SECURITY;
ALTER TABLE organization_modules NO FORCE ROW LEVEL SECURITY;
ALTER TABLE organization_modules DISABLE ROW LEVEL SECURITY;
ALTER TABLE configuration_versions NO FORCE ROW LEVEL SECURITY;
ALTER TABLE configuration_versions DISABLE ROW LEVEL SECURITY;

ALTER TABLE organization_settings DROP CONSTRAINT IF EXISTS org_settings_org_default_branch_fk;
ALTER TABLE organization_settings DROP CONSTRAINT IF EXISTS org_settings_org_active_cfg_fk;
ALTER TABLE custom_field_definitions DROP CONSTRAINT IF EXISTS custom_fields_org_cfg_fk;
ALTER TABLE organization_modules DROP CONSTRAINT IF EXISTS org_modules_org_cfg_fk;
ALTER TABLE configuration_versions DROP CONSTRAINT IF EXISTS config_versions_org_activated_by_fk;
ALTER TABLE configuration_versions DROP CONSTRAINT IF EXISTS config_versions_org_prev_fk;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("configuration", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
