# Disposable M0 Technical Spikes (`spikes/m0/`)

**Warning:** Disposable proof-of-concept for `M0-004`, `M0-005`, and `M0-006`. Not production code, not `backend/`, and **synthetic fixtures do not represent CA-approved accounting, costing, or tax policy**.

## Provisioning an Isolated Spike Database (Owner Action Required)

Do **not** run against any existing or production database. Using a PostgreSQL 18.7 superuser/admin session, create one disposable database and restricted roles (supply passwords outside Git):

```sql
CREATE DATABASE arvo_m0_spike;
CREATE ROLE arvo_spike_migrator LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD '<replace>';
CREATE ROLE arvo_spike_runtime LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD '<replace>';
CREATE ROLE arvo_spike_bootstrap LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD '<replace>';
CREATE ROLE arvo_spike_dispatcher LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD '<replace>';
CREATE ROLE arvo_spike_fn_owner NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
GRANT arvo_spike_fn_owner TO arvo_spike_migrator;
GRANT CONNECT, CREATE ON DATABASE arvo_m0_spike TO arvo_spike_migrator;
GRANT CONNECT ON DATABASE arvo_m0_spike TO arvo_spike_runtime, arvo_spike_bootstrap, arvo_spike_dispatcher;
```

Set these environment variables in your shell (never commit values):

- `ARVO_SPIKE_MIGRATOR_DSN` — connects as `arvo_spike_migrator` to `arvo_m0_spike`
- `ARVO_SPIKE_RUNTIME_DSN` — connects as `arvo_spike_runtime` to `arvo_m0_spike`
- `ARVO_SPIKE_BOOTSTRAP_DSN` — connects as `arvo_spike_bootstrap` to `arvo_m0_spike`
- `ARVO_SPIKE_DISPATCHER_DSN` — connects as `arvo_spike_dispatcher` to `arvo_m0_spike`

## Running Tests

From `spikes/m0/`:

```powershell
uv run pytest tests/test_posting_unit.py
uv run pytest tests/test_rls_pg.py tests/test_posting_pg.py
uv run ruff check .
```

`test_rls_pg.py` and `test_posting_pg.py` skip automatically with a clear reason if the isolated spike DSN environment variables are unset. Tear down with `DROP DATABASE arvo_m0_spike;` and drop the five spike roles after capturing evidence under `docs/testing/evidence/`.
