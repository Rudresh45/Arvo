# 0005_fix_journal_balanced_trigger.py - Fixes deferred journal trigger to inspect committed status instead of insert snapshot.
from django.db import migrations

FORWARD_SQL = """
CREATE OR REPLACE FUNCTION check_journal_balanced()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $$
DECLARE
    v_status varchar(16);
    v_lines integer;
    v_dr numeric(20, 2);
    v_cr numeric(20, 2);
BEGIN
    SELECT status INTO v_status
    FROM journal_entries
    WHERE organization_id = NEW.organization_id AND id = NEW.id;
    IF v_status IS DISTINCT FROM 'POSTED' THEN
        RAISE EXCEPTION 'journal_entry_not_posted';
    END IF;
    SELECT COUNT(*), COALESCE(SUM(debit), 0), COALESCE(SUM(credit), 0)
    INTO v_lines, v_dr, v_cr
    FROM journal_entry_lines
    WHERE organization_id = NEW.organization_id AND journal_entry_id = NEW.id;
    IF v_lines < 2 THEN
        RAISE EXCEPTION 'journal_requires_two_lines';
    END IF;
    IF v_dr <> v_cr THEN
        RAISE EXCEPTION 'journal_unbalanced dr=% cr=%', v_dr, v_cr;
    END IF;
    RETURN NULL;
END;
$$;
"""

REVERSE_SQL = """
CREATE OR REPLACE FUNCTION check_journal_balanced()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $$
DECLARE
    v_lines integer;
    v_dr numeric(20, 2);
    v_cr numeric(20, 2);
BEGIN
    IF NEW.status IS DISTINCT FROM 'POSTED' THEN
        RAISE EXCEPTION 'journal_entry_not_posted';
    END IF;
    SELECT COUNT(*), COALESCE(SUM(debit), 0), COALESCE(SUM(credit), 0)
    INTO v_lines, v_dr, v_cr
    FROM journal_entry_lines
    WHERE organization_id = NEW.organization_id AND journal_entry_id = NEW.id;
    IF v_lines < 2 THEN
        RAISE EXCEPTION 'journal_requires_two_lines';
    END IF;
    IF v_dr <> v_cr THEN
        RAISE EXCEPTION 'journal_unbalanced dr=% cr=%', v_dr, v_cr;
    END IF;
    RETURN NULL;
END;
$$;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("finance", "0004_billing_rls_and_fks"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
