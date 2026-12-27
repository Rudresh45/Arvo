# M0-006 — Toolchain Compatibility Evidence

**Date:** 2026-12-25  
**Environment:** Windows (win32 x86_64), `uv 0.12.19`, CPython `3.12.14`  
**Spike lockfile:** [spikes/m0/uv.lock](../../../spikes/m0/uv.lock) (disposable M0 spike; not production `backend/` lockfile)

## Commands Run and Actual Results

1. `Set-Location E:\arvo\spikes\m0; uv lock --python 3.12.14`
   - Result: `Resolved 25 packages in 1.43s` (exit 0)
2. `uv sync --python 3.12.14`
   - Result: `Installed 24 packages in 18.81s` (exit 0; Windows hardlink fallback warning only)
3. `uv run ruff check .` (after fixing `I001`, `FURB157`, `SIM117`)
   - Result: `All checks passed!` (exit 0)
4. `uv run pytest -v`
   - Result: `4 passed, 8 skipped in 0.38s` (exit 0)
   - Passed: `test_posting_unit.py` (4/4 — stack imports, Decimal rounding & float rejection, payload hash determinism & float rejection, balanced-journal validation)
   - Skipped: `test_rls_pg.py` (4/4) and `test_posting_pg.py` (4/4) — `isolated arvo_m0_spike DSNs not configured`

## Exact Resolved Versions (`spikes/m0/uv.lock`)

| Package | Version |
|---|---|
| Python | `3.12.14` |
| `django` | `5.2.20` |
| `djangorestframework` | `3.18.3` |
| `drf-spectacular` | `0.30.0` |
| `psycopg` / `psycopg-binary` | `3.3.11` |
| `asgiref` | `3.14.0` |
| `sqlparse` | `0.6.1` |
| `tzdata` | `2026.6` |
| `pytest` | `9.2.0` |
| `ruff` | `0.17.8` |

## Pending Compatibility Verification

- **PostgreSQL 18.7 live spike (`M0-004`, `M0-005`):** `postgresql-x64-18` service is running locally, but zero `PG*` / `ARVO_SPIKE_*` credentials exist in env; no connection attempted per approval rule #6. Live RLS, `FORCE ROW LEVEL SECURITY` + `SECURITY DEFINER`, deferred constraint triggers, immutability triggers, composite FKs, and concurrency tests remain `PENDING`.
- **Docker / Linux container wheel check:** Docker Desktop daemon is stopped; not started per approval rule #6.
- **Frontend Node LTS / npm lockfile (`shadcn/ui`, Tailwind, TanStack Query, RHF, Zod):** Deferred to M1 after M0 gate (local machine currently has Node `24.15.0` / npm `11.12.1`).

## Provisional `backend/` Bootstrap Note (2026-12-27)

- Ahead of the M0 gate, the repository already contains `backend/pyproject.toml`, `backend/uv.lock`, `backend/apps/identity/models.py`, `backend/apps/identity/migrations/0001_initial.py` (plus additive `0002_user_users_email_normalized_canonical_and_more.py`), and `docs/api/openapi.yaml` (tracked under `plan.md` `D-010` pending explicit owner confirmation of this early bootstrap exception).
- None of the `backend/` checks or tests were executed against live PostgreSQL 18.7 during this compatibility record.
- `docs/api/openapi.yaml` is NOT yet a verified API contract gate artifact and must be regenerated/validated only after real PostgreSQL-backed `backend/` tests pass.
