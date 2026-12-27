# ADR-0002 — Toolchain, Dependency Lock, and Infrastructure Baseline

**Status:** Accepted (runtime pin subject to verified compatibility; open infra items pending)  
**Date:** 2026-12-25 (updated 2026-12-27)  
**Task:** `M0-006`

## Context

`AGENTS.md` and companion docs propose Python 3.12+, Django 5.2 LTS, DRF, Psycopg 3, PostgreSQL 16/17, Next.js App Router, Tailwind CSS, and optional UI/state packages. The developer machine has `uv 0.12.19`, CPython `3.12.14` / `3.13.15` / `3.14.7` (via `uv`), running `postgresql-x64-18` (`18.7`), stopped Docker Desktop daemon (`29.8.1`), Node `24.15.0`, and npm `11.12.1`.

## Decision

1. **Python & backend:** Use `uv` (with `uv.lock`) + Python `3.12.14` + Django `5.2 LTS` + `djangorestframework` + `psycopg[binary]` v3 + `drf-spectacular` (pinned during M1/spike), tested for compatibility and recorded in `uv.lock`.
2. **Database:** Target the locally running **PostgreSQL 18.7** for approved isolated M0 spikes, subject to verified Django 5.2 LTS + Psycopg 3 compatibility (`M0-004`, `M0-005`, `M0-006`). **Do not start Docker Desktop or switch to PG 16/17 without recording a requirement.**
   - Note: Production/CI PostgreSQL major version (16, 17, or 18) must match the verified compatibility matrix before `M1-001`.
3. **Frontend (approved for M1 after M0 gate):** Next.js App Router, React, TypeScript, Tailwind CSS, `shadcn/ui`, TanStack Query, React Hook Form, and Zod. Do not install or scaffold `frontend/` during M0.
4. **No unapproved infrastructure:** Keep one modular monolith + one primary PostgreSQL database (durable jobs & transactional outbox in PG). Do not introduce Redis, Celery, Kafka, OpenSearch, or a second FastAPI backend without measured need and a new ADR.

## Compatibility Evidence

Recorded in `spikes/m0/uv.lock` and [docs/testing/evidence/m0-006-compatibility.md](../../testing/evidence/m0-006-compatibility.md). A provisional `backend/uv.lock` and `backend/pyproject.toml` also exist ahead of the M0 gate (tracked under `plan.md` `D-010`, pending owner confirmation of the early bootstrap exception and live PostgreSQL 18.7 verification). Live PostgreSQL 18.7 runtime compatibility remains `PENDING` isolated DB credentials.

## Open Infrastructure Decisions (Still Pending Before M1/M6)

- Production/CI PostgreSQL major version alignment (18.x vs 16/17.x) and Docker Compose requirement.
- Node.js exact LTS major pin for CI and frontend (currently local `24.15.0` — verify Next.js/Playwright compatibility before M1).
- Connection pooling mode (direct vs PgBouncer transaction pooling) — verify `set_config(..., true)` under chosen pooler.
- Private object storage provider, upload MIME/size limits, malware scanning, and quarantine lifecycle.
- Transactional email adapter (password reset, invitations, notifications).
- Hosting, TLS ingress, secret manager, structured logs/metrics/alerts, backup/PITR retention, SLO, RPO/RTO targets, and budget.
- Note: On Windows, `psycopg[binary]` works locally; Linux container image tags will be verified when Docker is enabled in M1.
