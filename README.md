# Arvo ERP

Configurable, multi-tenant Indian building-materials distribution and wholesale ERP SaaS (Django 5.2 LTS, DRF, PostgreSQL 18, Next.js App Router).

**Authority:** [plan.md](plan.md) and ADRs under `docs/architecture/adr/` govern scope and gates. Coding rules live solely in [AGENTS.md](AGENTS.md). M0 business/CA/tax/live-PG signoffs remain tracked as `BLOCKED` in [docs/releases/m0-gate-checklist.md](docs/releases/m0-gate-checklist.md); `M1-01` infrastructure scaffolding is in progress.

## Repository Layout

- `backend/` — Django modular monolith (`config/`, `common/`, `apps/identity/`, `tests/`, `Dockerfile`).
- `spikes/m0/` — Disposable M0 PostgreSQL RLS, Decimal posting, golden-fixture, and `M0-008` validators.
- `docs/` — ADRs, draft requirements, schema phase-order plan, API error catalogue, OpenAPI (not yet live-PG verified), compatibility evidence, and M0 gate checklist.
- `compose.yaml` — Local PostgreSQL 18 + backend dev stack (bound to `127.0.0.1`).
- `.github/workflows/ci.yml` — Backend checks, migrations, `ruff`, `pytest`, and spike unit tests.

## Quick Verification

Backend (from `backend/`):
```powershell
$env:DJANGO_SETTINGS_MODULE = "config.settings.test"
uv run ruff check .
uv run python manage.py check
uv run python manage.py makemigrations --check --dry-run
uv run pytest -q
```

Spikes (from `spikes/m0/`):
```powershell
uv run ruff check .
uv run pytest -v
```

For isolated PostgreSQL 18.7 spike execution (`test_rls_pg.py`, `test_posting_pg.py`), follow [spikes/m0/README.md](spikes/m0/README.md).
