# 0003_published_template_immutable.py - Prevents mutation or deletion of published global business templates.
from django.db import migrations

FORWARD_SQL = """
CREATE OR REPLACE FUNCTION guard_published_business_template()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog
AS $$
BEGIN
    IF OLD.status = 'PUBLISHED' THEN
        RAISE EXCEPTION 'published_business_template_immutable';
    END IF;
    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER business_templates_published_immutable
    BEFORE UPDATE OR DELETE ON business_templates
    FOR EACH ROW EXECUTE FUNCTION guard_published_business_template();
"""

REVERSE_SQL = """
DROP TRIGGER IF EXISTS business_templates_published_immutable ON business_templates;
DROP FUNCTION IF EXISTS guard_published_business_template();
"""


class Migration(migrations.Migration):
    dependencies = [
        ("configuration", "0002_configuration_rls_and_fks"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
