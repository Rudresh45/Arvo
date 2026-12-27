-- 01_rls_schema.sql - Defines disposable RLS tenant, bootstrap, and dispatcher spike schema.
CREATE SCHEMA IF NOT EXISTS spike_rls;

REVOKE ALL ON SCHEMA spike_rls FROM PUBLIC;
GRANT USAGE ON SCHEMA spike_rls TO arvo_spike_runtime, arvo_spike_bootstrap, arvo_spike_dispatcher;

CREATE TABLE spike_rls.organizations (
    id uuid PRIMARY KEY,
    slug varchar(100) NOT NULL UNIQUE
);

CREATE TABLE spike_rls.users (
    id uuid PRIMARY KEY,
    email varchar(254) NOT NULL UNIQUE
);

CREATE TABLE spike_rls.memberships (
    id uuid PRIMARY KEY,
    organization_id uuid NOT NULL REFERENCES spike_rls.organizations(id),
    user_id uuid NOT NULL REFERENCES spike_rls.users(id),
    status varchar(32) NOT NULL CHECK (status IN ('ACTIVE', 'SUSPENDED', 'REVOKED')),
    UNIQUE (organization_id, id),
    UNIQUE (organization_id, user_id)
);

CREATE TABLE spike_rls.branches (
    id uuid PRIMARY KEY,
    organization_id uuid NOT NULL REFERENCES spike_rls.organizations(id),
    code varchar(40) NOT NULL,
    name varchar(120) NOT NULL,
    UNIQUE (organization_id, id),
    UNIQUE (organization_id, code)
);

CREATE TABLE spike_rls.warehouses (
    id uuid PRIMARY KEY,
    organization_id uuid NOT NULL REFERENCES spike_rls.organizations(id),
    branch_id uuid NOT NULL,
    code varchar(40) NOT NULL,
    UNIQUE (organization_id, id),
    UNIQUE (organization_id, code),
    FOREIGN KEY (organization_id, branch_id)
        REFERENCES spike_rls.branches (organization_id, id)
);

CREATE TABLE spike_rls.durable_jobs (
    id uuid PRIMARY KEY,
    organization_id uuid NOT NULL REFERENCES spike_rls.organizations(id),
    job_type varchar(80) NOT NULL,
    payload jsonb NOT NULL DEFAULT '{}'::jsonb,
    status varchar(24) NOT NULL CHECK (status IN ('PENDING', 'LEASED', 'DONE', 'FAILED')),
    next_run_at timestamptz NOT NULL,
    lease_until timestamptz,
    lease_owner varchar(80),
    UNIQUE (organization_id, id)
);

CREATE INDEX durable_jobs_poll_idx
    ON spike_rls.durable_jobs (next_run_at, id)
    WHERE status = 'PENDING';

ALTER TABLE spike_rls.memberships ENABLE ROW LEVEL SECURITY;
ALTER TABLE spike_rls.memberships FORCE ROW LEVEL SECURITY;
ALTER TABLE spike_rls.branches ENABLE ROW LEVEL SECURITY;
ALTER TABLE spike_rls.branches FORCE ROW LEVEL SECURITY;
ALTER TABLE spike_rls.warehouses ENABLE ROW LEVEL SECURITY;
ALTER TABLE spike_rls.warehouses FORCE ROW LEVEL SECURITY;
ALTER TABLE spike_rls.durable_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE spike_rls.durable_jobs FORCE ROW LEVEL SECURITY;

CREATE POLICY memberships_runtime_scope ON spike_rls.memberships
    FOR ALL TO arvo_spike_runtime
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);

CREATE POLICY memberships_owner_scope ON spike_rls.memberships
    FOR ALL TO arvo_spike_migrator
    USING (true)
    WITH CHECK (true);

CREATE POLICY branches_runtime_scope ON spike_rls.branches
    FOR ALL TO arvo_spike_runtime
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);

CREATE POLICY branches_owner_scope ON spike_rls.branches
    FOR ALL TO arvo_spike_migrator
    USING (true)
    WITH CHECK (true);

CREATE POLICY warehouses_runtime_scope ON spike_rls.warehouses
    FOR ALL TO arvo_spike_runtime
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);

CREATE POLICY warehouses_owner_scope ON spike_rls.warehouses
    FOR ALL TO arvo_spike_migrator
    USING (true)
    WITH CHECK (true);

CREATE POLICY durable_jobs_runtime_scope ON spike_rls.durable_jobs
    FOR ALL TO arvo_spike_runtime
    USING (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = nullif(current_setting('app.organization_id', true), '')::uuid);

CREATE POLICY durable_jobs_owner_scope ON spike_rls.durable_jobs
    FOR ALL TO arvo_spike_migrator
    USING (true)
    WITH CHECK (true);

GRANT SELECT, INSERT, UPDATE ON spike_rls.memberships, spike_rls.branches, spike_rls.warehouses, spike_rls.durable_jobs
    TO arvo_spike_runtime;

CREATE OR REPLACE FUNCTION spike_rls.resolve_user_memberships(p_user_id uuid)
RETURNS TABLE (organization_id uuid, membership_id uuid, status varchar)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog, spike_rls
AS $$
    SELECT m.organization_id, m.id, m.status
    FROM spike_rls.memberships m
    WHERE m.user_id = p_user_id
    ORDER BY m.organization_id;
$$;

CREATE OR REPLACE FUNCTION spike_rls.claim_due_jobs(
    p_limit integer,
    p_lease_owner text,
    p_lease_seconds integer
)
RETURNS TABLE (job_id uuid, organization_id uuid, job_type varchar)
LANGUAGE sql
VOLATILE
SECURITY DEFINER
SET search_path = pg_catalog, spike_rls
AS $$
    WITH picked AS (
        SELECT id
        FROM spike_rls.durable_jobs
        WHERE status = 'PENDING' AND next_run_at <= now()
        ORDER BY next_run_at, id
        LIMIT GREATEST(1, LEAST(p_limit, 100))
        FOR UPDATE SKIP LOCKED
    )
    UPDATE spike_rls.durable_jobs j
    SET status = 'LEASED',
        lease_owner = p_lease_owner,
        lease_until = now() + make_interval(secs => GREATEST(1, p_lease_seconds))
    FROM picked
    WHERE j.id = picked.id
    RETURNING j.id, j.organization_id, j.job_type;
$$;

REVOKE ALL ON FUNCTION spike_rls.resolve_user_memberships(uuid) FROM PUBLIC;
REVOKE ALL ON FUNCTION spike_rls.claim_due_jobs(integer, text, integer) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION spike_rls.resolve_user_memberships(uuid) TO arvo_spike_bootstrap;
GRANT EXECUTE ON FUNCTION spike_rls.claim_due_jobs(integer, text, integer) TO arvo_spike_dispatcher;
