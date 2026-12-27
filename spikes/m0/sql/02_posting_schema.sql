-- 02_posting_schema.sql - Defines disposable Decimal posting, immutability, and idempotency spike schema.
CREATE SCHEMA IF NOT EXISTS spike_post;

REVOKE ALL ON SCHEMA spike_post FROM PUBLIC;
GRANT USAGE ON SCHEMA spike_post TO arvo_spike_runtime;

CREATE TABLE spike_post.fiscal_periods (
    id uuid PRIMARY KEY,
    organization_id uuid NOT NULL,
    name varchar(40) NOT NULL,
    status varchar(16) NOT NULL CHECK (status IN ('OPEN', 'CLOSED')),
    UNIQUE (organization_id, id)
);

CREATE TABLE spike_post.stock_balances (
    id uuid PRIMARY KEY,
    organization_id uuid NOT NULL,
    warehouse_id uuid NOT NULL,
    variant_id uuid NOT NULL,
    on_hand numeric(20, 6) NOT NULL DEFAULT 0,
    reserved numeric(20, 6) NOT NULL DEFAULT 0,
    inventory_value numeric(20, 2) NOT NULL DEFAULT 0,
    UNIQUE (organization_id, id),
    UNIQUE (organization_id, warehouse_id, variant_id),
    CHECK (on_hand >= 0 AND reserved >= 0 AND reserved <= on_hand),
    CHECK (inventory_value >= 0 AND (on_hand > 0 OR inventory_value = 0))
);

CREATE TABLE spike_post.idempotency_keys (
    id uuid PRIMARY KEY,
    organization_id uuid NOT NULL,
    operation varchar(80) NOT NULL,
    actor_id uuid NOT NULL,
    idem_key varchar(150) NOT NULL,
    request_hash varchar(64) NOT NULL,
    posting_id uuid,
    result_payload jsonb,
    UNIQUE (organization_id, id),
    UNIQUE (organization_id, operation, actor_id, idem_key)
);

CREATE TABLE spike_post.stock_movements (
    id uuid PRIMARY KEY,
    organization_id uuid NOT NULL,
    posting_id uuid NOT NULL,
    warehouse_id uuid NOT NULL,
    variant_id uuid NOT NULL,
    qty_delta numeric(20, 6) NOT NULL CHECK (qty_delta <> 0),
    value_delta numeric(20, 2) NOT NULL,
    reversal_of_id uuid,
    UNIQUE (organization_id, id),
    CONSTRAINT stock_movements_unique_reversal UNIQUE (organization_id, reversal_of_id),
    CHECK (reversal_of_id IS NULL OR reversal_of_id <> id),
    FOREIGN KEY (organization_id, reversal_of_id)
        REFERENCES spike_post.stock_movements (organization_id, id)
);

CREATE TABLE spike_post.journal_entries (
    id uuid PRIMARY KEY,
    organization_id uuid NOT NULL,
    fiscal_period_id uuid NOT NULL,
    posting_id uuid NOT NULL,
    description varchar(200) NOT NULL,
    status varchar(16) NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT', 'POSTED')),
    reversal_of_id uuid,
    UNIQUE (organization_id, id),
    CONSTRAINT journal_entries_unique_reversal UNIQUE (organization_id, reversal_of_id),
    CHECK (reversal_of_id IS NULL OR reversal_of_id <> id),
    FOREIGN KEY (organization_id, fiscal_period_id)
        REFERENCES spike_post.fiscal_periods (organization_id, id),
    FOREIGN KEY (organization_id, reversal_of_id)
        REFERENCES spike_post.journal_entries (organization_id, id)
);

CREATE TABLE spike_post.journal_entry_lines (
    id uuid PRIMARY KEY,
    organization_id uuid NOT NULL,
    journal_entry_id uuid NOT NULL,
    line_no integer NOT NULL,
    account_code varchar(40) NOT NULL,
    debit numeric(20, 2) NOT NULL DEFAULT 0,
    credit numeric(20, 2) NOT NULL DEFAULT 0,
    UNIQUE (organization_id, id),
    UNIQUE (organization_id, journal_entry_id, line_no),
    FOREIGN KEY (organization_id, journal_entry_id)
        REFERENCES spike_post.journal_entries (organization_id, id),
    CHECK (
        debit >= 0 AND credit >= 0 AND
        ((debit > 0 AND credit = 0) OR (credit > 0 AND debit = 0))
    )
);

CREATE TABLE spike_post.outbox_events (
    id uuid PRIMARY KEY,
    organization_id uuid NOT NULL,
    posting_id uuid NOT NULL,
    event_type varchar(100) NOT NULL,
    payload jsonb NOT NULL,
    status varchar(24) NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'PUBLISHED')),
    UNIQUE (organization_id, id)
);

CREATE OR REPLACE FUNCTION spike_post.reject_mutation()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, spike_post
AS $$
BEGIN
    RAISE EXCEPTION 'immutable_ledger_row';
END;
$$;

CREATE OR REPLACE FUNCTION spike_post.guard_journal_entry_mutation()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, spike_post
AS $$
BEGIN
    IF TG_OP = 'UPDATE'
       AND OLD.status = 'DRAFT'
       AND NEW.status = 'POSTED'
       AND NEW.id IS NOT DISTINCT FROM OLD.id
       AND NEW.organization_id IS NOT DISTINCT FROM OLD.organization_id
       AND NEW.fiscal_period_id IS NOT DISTINCT FROM OLD.fiscal_period_id
       AND NEW.posting_id IS NOT DISTINCT FROM OLD.posting_id
       AND NEW.description IS NOT DISTINCT FROM OLD.description
       AND NEW.reversal_of_id IS NOT DISTINCT FROM OLD.reversal_of_id
    THEN
        RETURN NEW;
    END IF;
    RAISE EXCEPTION 'immutable_ledger_row';
END;
$$;

CREATE OR REPLACE FUNCTION spike_post.require_draft_journal_for_line()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, spike_post
AS $$
DECLARE
    v_status varchar(16);
BEGIN
    SELECT status INTO v_status
    FROM spike_post.journal_entries
    WHERE organization_id = NEW.organization_id AND id = NEW.journal_entry_id
    FOR SHARE;

    IF v_status IS DISTINCT FROM 'DRAFT' THEN
        RAISE EXCEPTION 'journal_entry_not_draft';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER stock_movements_immutable
    BEFORE UPDATE OR DELETE ON spike_post.stock_movements
    FOR EACH ROW EXECUTE FUNCTION spike_post.reject_mutation();

CREATE TRIGGER journal_entries_immutable
    BEFORE UPDATE OR DELETE ON spike_post.journal_entries
    FOR EACH ROW EXECUTE FUNCTION spike_post.guard_journal_entry_mutation();

CREATE TRIGGER journal_entry_lines_immutable
    BEFORE UPDATE OR DELETE ON spike_post.journal_entry_lines
    FOR EACH ROW EXECUTE FUNCTION spike_post.reject_mutation();

CREATE TRIGGER journal_entry_lines_require_draft
    BEFORE INSERT ON spike_post.journal_entry_lines
    FOR EACH ROW EXECUTE FUNCTION spike_post.require_draft_journal_for_line();

CREATE OR REPLACE FUNCTION spike_post.check_journal_balanced()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, spike_post
AS $$
DECLARE
    v_entry_id uuid;
    v_org_id uuid;
    v_status varchar(16);
    v_lines integer;
    v_dr numeric(20, 2);
    v_cr numeric(20, 2);
BEGIN
    IF TG_TABLE_NAME = 'journal_entries' THEN
        v_entry_id := NEW.id;
        v_org_id := NEW.organization_id;
    ELSE
        v_entry_id := NEW.journal_entry_id;
        v_org_id := NEW.organization_id;
    END IF;

    SELECT status INTO v_status
    FROM spike_post.journal_entries
    WHERE organization_id = v_org_id AND id = v_entry_id;

    IF v_status IS DISTINCT FROM 'POSTED' THEN
        RAISE EXCEPTION 'journal_entry_not_posted';
    END IF;

    SELECT COUNT(*), COALESCE(SUM(debit), 0), COALESCE(SUM(credit), 0)
    INTO v_lines, v_dr, v_cr
    FROM spike_post.journal_entry_lines
    WHERE organization_id = v_org_id AND journal_entry_id = v_entry_id;

    IF v_lines < 2 THEN
        RAISE EXCEPTION 'journal_requires_two_lines';
    END IF;
    IF v_dr <> v_cr THEN
        RAISE EXCEPTION 'journal_unbalanced dr=% cr=%', v_dr, v_cr;
    END IF;
    RETURN NULL;
END;
$$;

CREATE CONSTRAINT TRIGGER journal_entry_header_balanced
    AFTER INSERT OR UPDATE ON spike_post.journal_entries
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION spike_post.check_journal_balanced();

CREATE CONSTRAINT TRIGGER journal_entry_line_balanced
    AFTER INSERT ON spike_post.journal_entry_lines
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION spike_post.check_journal_balanced();

ALTER TABLE spike_post.fiscal_periods ENABLE ROW LEVEL SECURITY;
ALTER TABLE spike_post.fiscal_periods FORCE ROW LEVEL SECURITY;
ALTER TABLE spike_post.stock_balances ENABLE ROW LEVEL SECURITY;
ALTER TABLE spike_post.stock_balances FORCE ROW LEVEL SECURITY;
ALTER TABLE spike_post.idempotency_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE spike_post.idempotency_keys FORCE ROW LEVEL SECURITY;
ALTER TABLE spike_post.stock_movements ENABLE ROW LEVEL SECURITY;
ALTER TABLE spike_post.stock_movements FORCE ROW LEVEL SECURITY;
ALTER TABLE spike_post.journal_entries ENABLE ROW LEVEL SECURITY;
ALTER TABLE spike_post.journal_entries FORCE ROW LEVEL SECURITY;
ALTER TABLE spike_post.journal_entry_lines ENABLE ROW LEVEL SECURITY;
ALTER TABLE spike_post.journal_entry_lines FORCE ROW LEVEL SECURITY;
ALTER TABLE spike_post.outbox_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE spike_post.outbox_events FORCE ROW LEVEL SECURITY;

CREATE POLICY fp_runtime ON spike_post.fiscal_periods FOR ALL TO arvo_spike_runtime
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);
CREATE POLICY fp_owner ON spike_post.fiscal_periods FOR ALL TO arvo_spike_migrator USING (true) WITH CHECK (true);

CREATE POLICY sb_runtime ON spike_post.stock_balances FOR ALL TO arvo_spike_runtime
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);
CREATE POLICY sb_owner ON spike_post.stock_balances FOR ALL TO arvo_spike_migrator USING (true) WITH CHECK (true);

CREATE POLICY ik_runtime ON spike_post.idempotency_keys FOR ALL TO arvo_spike_runtime
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);
CREATE POLICY ik_owner ON spike_post.idempotency_keys FOR ALL TO arvo_spike_migrator USING (true) WITH CHECK (true);

CREATE POLICY sm_runtime ON spike_post.stock_movements FOR ALL TO arvo_spike_runtime
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);
CREATE POLICY sm_owner ON spike_post.stock_movements FOR ALL TO arvo_spike_migrator USING (true) WITH CHECK (true);

CREATE POLICY je_runtime ON spike_post.journal_entries FOR ALL TO arvo_spike_runtime
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);
CREATE POLICY je_owner ON spike_post.journal_entries FOR ALL TO arvo_spike_migrator USING (true) WITH CHECK (true);

CREATE POLICY jl_runtime ON spike_post.journal_entry_lines FOR ALL TO arvo_spike_runtime
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);
CREATE POLICY jl_owner ON spike_post.journal_entry_lines FOR ALL TO arvo_spike_migrator USING (true) WITH CHECK (true);

CREATE POLICY oe_runtime ON spike_post.outbox_events FOR ALL TO arvo_spike_runtime
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);
CREATE POLICY oe_owner ON spike_post.outbox_events FOR ALL TO arvo_spike_migrator USING (true) WITH CHECK (true);

GRANT SELECT, INSERT, UPDATE ON spike_post.fiscal_periods, spike_post.stock_balances, spike_post.idempotency_keys, spike_post.outbox_events
    TO arvo_spike_runtime;
GRANT SELECT, INSERT ON spike_post.stock_movements, spike_post.journal_entries, spike_post.journal_entry_lines
    TO arvo_spike_runtime;
GRANT UPDATE (status) ON spike_post.journal_entries TO arvo_spike_runtime;
