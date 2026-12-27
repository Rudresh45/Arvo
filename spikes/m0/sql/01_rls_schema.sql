-- 01_rls_schema.sql - Defines disposable RLS tenant, bootstrap, and dispatcher spike schema.
CREATE SCHEMA IF NOT EXISTS spike_rls;

REVOKE ALL ON SCHEMA spike_rls FROM PUBLIC;
GRANT USAGE ON SCHEMA spike_rls TO arvo_spike_runtime, arvo_spike_bootstrap, arvo_spike_dispatcher, arvo_spike_fn_owner;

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

CREATE INDEX memberships_user_id_idx
    ON spike_rls.memberships (user_id, organization_id);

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
    UNIQUE (organization_id, id),
    CHECK (status <> 'LEASED' OR lease_until IS NOT NULL)
);

CREATE INDEX durable_jobs_pending_idx
    ON spike_rls.durable_jobs (next_run_at, id)
    WHERE status = 'PENDING';

CREATE INDEX durable_jobs_leased_idx
    ON spike_rls.durable_jobs (lease_until, id)
    WHERE status = 'LEASED';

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

CREATE POLICY memberships_fn_owner_read ON spike_rls.memberships
    FOR SELECT TO arvo_spike_fn_owner
    USING (true);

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

CREATE POLICY durable_jobs_fn_owner_read ON spike_rls.durable_jobs
    FOR SELECT TO arvo_spike_fn_owner
    USING (true);

CREATE POLICY durable_jobs_fn_owner_update ON spike_rls.durable_jobs
    FOR UPDATE TO arvo_spike_fn_owner
    USING (true)
    WITH CHECK (true);

CREATE POLICY durable_jobs_owner_scope ON spike_rls.durable_jobs
    FOR ALL TO arvo_spike_migrator
    USING (true)
    WITH CHECK (true);

GRANT SELECT, INSERT, UPDATE ON spike_rls.memberships, spike_rls.branches, spike_rls.warehouses, spike_rls.durable_jobs
    TO arvo_spike_runtime;
GRANT SELECT ON spike_rls.memberships TO arvo_spike_fn_owner;
GRANT SELECT, UPDATE (status, lease_owner, lease_until) ON spike_rls.durable_jobs TO arvo_spike_fn_owner;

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
LANGUAGE plpgsql
VOLATILE
SECURITY DEFINER
SET search_path = pg_catalog, spike_rls
AS $$
BEGIN
    IF p_limit IS NULL OR p_limit < 1 THEN
        RAISE EXCEPTION 'invalid_job_limit';
    END IF;
    IF p_lease_owner IS NULL OR btrim(p_lease_owner, E' \t\r\n') = '' OR char_length(p_lease_owner) > 80 THEN
        RAISE EXCEPTION 'invalid_lease_owner';
    END IF;
    IF p_lease_seconds IS NULL OR p_lease_seconds < 1 OR p_lease_seconds > 3600 THEN
        RAISE EXCEPTION 'invalid_lease_seconds';
    END IF;

    RETURN QUERY
    WITH picked AS (
        SELECT id
        FROM spike_rls.durable_jobs
        WHERE (status = 'PENDING' AND next_run_at <= now())
           OR (status = 'LEASED' AND lease_until <= now())
        ORDER BY next_run_at, id
        LIMIT LEAST(p_limit, 100)
        FOR UPDATE SKIP LOCKED
    )
    UPDATE spike_rls.durable_jobs j
    SET status = 'LEASED',
        lease_owner = p_lease_owner,
        lease_until = now() + make_interval(secs => p_lease_seconds)
    FROM picked
    WHERE j.id = picked.id
    RETURNING j.id, j.organization_id, j.job_type;
END;
$$;

REVOKE ALL ON FUNCTION spike_rls.resolve_user_memberships(uuid) FROM PUBLIC;
REVOKE ALL ON FUNCTION spike_rls.claim_due_jobs(integer, text, integer) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION spike_rls.resolve_user_memberships(uuid) TO arvo_spike_bootstrap;
GRANT EXECUTE ON FUNCTION spike_rls.claim_due_jobs(integer, text, integer) TO arvo_spike_dispatcher;

GRANT CREATE ON SCHEMA spike_rls TO arvo_spike_fn_owner;
ALTER FUNCTION spike_rls.resolve_user_memberships(uuid) OWNER TO arvo_spike_fn_owner;
ALTER FUNCTION spike_rls.claim_due_jobs(integer, text, integer) OWNER TO arvo_spike_fn_owner;
REVOKE CREATE ON SCHEMA spike_rls FROM arvo_spike_fn_owner;
