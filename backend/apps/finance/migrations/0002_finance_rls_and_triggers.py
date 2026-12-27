# 0002_finance_rls_and_triggers.py - Adds composite FKs, forced RLS, and journal lifecycle balance triggers.
from django.db import migrations

from common.db.rls_sql import build_tenant_rls_sql

BASE_FORWARD, BASE_REVERSE = build_tenant_rls_sql(
    tables=(
        "accounts",
        "fiscal_years",
        "fiscal_periods",
        "account_mappings",
        "journal_entries",
        "journal_entry_lines",
    ),
    composite_fks=(
        ("accounts", "acct_org_parent_fk", "parent_id", "accounts"),
        ("fiscal_periods", "fp_org_fy_fk", "fiscal_year_id", "fiscal_years"),
        ("fiscal_periods", "fp_org_closed_by_fk", "closed_by_id", "memberships"),
        ("account_mappings", "amap_org_cfg_fk", "configuration_id", "configuration_versions"),
        ("account_mappings", "amap_org_acct_fk", "account_id", "accounts"),
        ("account_mappings", "amap_org_cat_fk", "category_id", "product_categories"),
        ("account_mappings", "amap_org_br_fk", "branch_id", "branches"),
        ("journal_entries", "je_org_br_fk", "branch_id", "branches"),
        ("journal_entries", "je_org_fp_fk", "fiscal_period_id", "fiscal_periods"),
        ("journal_entries", "je_org_rev_fk", "reversal_of_id", "journal_entries"),
        ("journal_entries", "je_org_posted_by_fk", "posted_by_id", "memberships"),
        ("journal_entry_lines", "jl_org_je_fk", "journal_entry_id", "journal_entries"),
        ("journal_entry_lines", "jl_org_acct_fk", "account_id", "accounts"),
        ("journal_entry_lines", "jl_org_cust_fk", "customer_id", "customers"),
        ("journal_entry_lines", "jl_org_supp_fk", "supplier_id", "suppliers"),
        ("journal_entry_lines", "jl_org_wh_fk", "warehouse_id", "warehouses"),
    ),
    immutable_tables=("journal_entry_lines",),
    trigger_fn_name="reject_journal_line_mutation",
)

EXTRA_FORWARD = """
CREATE OR REPLACE FUNCTION guard_journal_entry_mutation()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $$
BEGIN
    IF TG_OP = 'UPDATE'
       AND OLD.status = 'DRAFT'
       AND NEW.status = 'POSTED'
       AND NEW.id IS NOT DISTINCT FROM OLD.id
       AND NEW.organization_id IS NOT DISTINCT FROM OLD.organization_id
       AND NEW.branch_id IS NOT DISTINCT FROM OLD.branch_id
       AND NEW.number IS NOT DISTINCT FROM OLD.number
       AND NEW.fiscal_period_id IS NOT DISTINCT FROM OLD.fiscal_period_id
       AND NEW.posting_id IS NOT DISTINCT FROM OLD.posting_id
       AND NEW.entry_date IS NOT DISTINCT FROM OLD.entry_date
       AND NEW.posted_at IS NOT DISTINCT FROM OLD.posted_at
       AND NEW.currency IS NOT DISTINCT FROM OLD.currency
       AND NEW.description IS NOT DISTINCT FROM OLD.description
       AND NEW.reversal_of_id IS NOT DISTINCT FROM OLD.reversal_of_id
       AND NEW.posted_by_id IS NOT DISTINCT FROM OLD.posted_by_id
    THEN
        RETURN NEW;
    END IF;
    RAISE EXCEPTION 'immutable_ledger_row';
END;
$$;

CREATE TRIGGER journal_entries_immutable
    BEFORE UPDATE OR DELETE ON journal_entries
    FOR EACH ROW EXECUTE FUNCTION guard_journal_entry_mutation();

CREATE OR REPLACE FUNCTION require_draft_journal_for_line()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $$
DECLARE
    v_status varchar(16);
BEGIN
    SELECT status INTO v_status
    FROM journal_entries
    WHERE organization_id = NEW.organization_id AND id = NEW.journal_entry_id
    FOR SHARE;
    IF v_status IS DISTINCT FROM 'DRAFT' THEN
        RAISE EXCEPTION 'journal_entry_not_draft';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER journal_entry_lines_require_draft
    BEFORE INSERT ON journal_entry_lines
    FOR EACH ROW EXECUTE FUNCTION require_draft_journal_for_line();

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

CREATE CONSTRAINT TRIGGER journal_entry_balanced
    AFTER INSERT OR UPDATE OF status ON journal_entries
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION check_journal_balanced();
"""

EXTRA_REVERSE = """
DROP TRIGGER IF EXISTS journal_entry_balanced ON journal_entries;
DROP FUNCTION IF EXISTS check_journal_balanced();
DROP TRIGGER IF EXISTS journal_entry_lines_require_draft ON journal_entry_lines;
DROP FUNCTION IF EXISTS require_draft_journal_for_line();
DROP TRIGGER IF EXISTS journal_entries_immutable ON journal_entries;
DROP FUNCTION IF EXISTS guard_journal_entry_mutation();
"""


class Migration(migrations.Migration):
    dependencies = [
        ("finance", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(
            sql=BASE_FORWARD + "\n" + EXTRA_FORWARD,
            reverse_sql=EXTRA_REVERSE + "\n" + BASE_REVERSE,
        ),
    ]
