# ADR-0004 — Tenancy, PostgreSQL RLS, Bootstrap, and Worker Roles

**Status:** Proposed (pending live PostgreSQL 18.7 verification in `M0-004`)  
**Date:** 2026-12-25  
**Task:** `M0-004` (companion `M0-05`)

## Context

Every tenant-owned table (`T`, 121 of 131 proposed tables) carries `organization_id NOT NULL` and requires PostgreSQL Row-Level Security (RLS) plus composite tenant-consistent foreign keys as defense in depth. Two flows must operate before a single tenant context is selected:
1. **Identity bootstrap:** Resolving an authenticated user's active memberships before `app.organization_id` is set.
2. **Worker job claim:** Picking due rows across tenants from `durable_jobs` / `outbox_events` without exposing business tables to the dispatcher.

Additionally, `FORCE ROW LEVEL SECURITY` applies even to the table owner in PostgreSQL (unless the role has `BYPASSRLS` or matches an explicit policy).

## Proposed Design

1. **Separated PostgreSQL roles (zero shared credentials):**
   - `arvo_migrator`: schema owner used strictly by migrations/provisioning; never used by API or worker runtime.
   - `arvo_runtime`: `NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS`; receives explicit per-table grants only; **no `UPDATE`/`DELETE`** on immutable ledger tables (`stock_movements`, `journal_entries`, `journal_entry_lines`, `audit_logs`, etc.).
   - `arvo_bootstrap`: `NOBYPASSRLS`; no direct `SELECT` on `memberships`. Granted `EXECUTE` only on a narrow `SECURITY DEFINER` function `resolve_user_memberships(p_user_id uuid)` returning `(organization_id, membership_id, status)`.
   - `arvo_dispatcher`: `NOBYPASSRLS`; no direct table grants on business tables or job payloads. Granted `EXECUTE` only on `claim_due_jobs(p_limit int, p_lease_owner text, p_lease_seconds int)` returning `(job_id, organization_id, job_type)` via `FOR UPDATE SKIP LOCKED`.
2. **Owner / `FORCE RLS` handling for the two `SECURITY DEFINER` functions:**
   - Validate in `M0-004` using explicit narrow RLS policies scoped to `current_user = 'arvo_migrator'` (or dedicated `NOLOGIN` owner role `arvo_fn_owner`) with `FORCE ROW LEVEL SECURITY` retained on all tenant tables, `SET search_path = pg_catalog, public`, `REVOKE ALL FROM PUBLIC`, and least-privilege `GRANT EXECUTE`.
   - `arvo_runtime` never owns any table and never receives `EXECUTE` on the dispatcher function.
3. **Tenant-consistent composite foreign keys:** Every tenant-owned table has `UNIQUE (organization_id, id)`. Every tenant-to-tenant FK uses `(organization_id, parent_id) REFERENCES parent (organization_id, id)`.
4. **Transaction-local context & fail-closed RLS:**
   - Policy predicate (both `USING` and `WITH CHECK`):
     `organization_id = nullif(current_setting('app.organization_id', true), '')::uuid`
   - Application sets context strictly inside an explicit transaction using parameterized `SELECT set_config('app.organization_id', %s, true)` after server-side membership validation.
   - Missing or empty context yields zero rows on reads and rejects writes.
   - Pooled connection reuse must observe cleared context after `COMMIT` or `ROLLBACK`.

## Verification Criteria (`M0-004`)

- Non-owner `arvo_runtime` with unset context reads 0 rows and fails insert/update.
- Setting Tenant A blocks reading/writing Tenant B rows even by direct PK.
- Cross-tenant composite FK insert fails at DB constraint level.
- After transaction `COMMIT`/`ROLLBACK` on a reused connection, `current_setting('app.organization_id', true)` is empty/null and tenant reads fail closed.
- `arvo_bootstrap` can list only the requested user's membership identifiers and cannot read `branches`/`warehouses` or other tenant rows.
- `arvo_dispatcher` claims due jobs via `SKIP LOCKED` without reading business tables, then execution switches to `arvo_runtime` + tenant context.
- Immutable tables reject `UPDATE`/`DELETE` from `arvo_runtime` AND via trigger.

## Open Follow-Up

- Verify identical behavior under PgBouncer transaction pooling once pooling infrastructure is chosen (`ADR-0002`).
- Decide whether `memberships` needs an additional column-level or table-level grant split for staff-username login lookup before authentication completes.
