# ADR-0005 — Open Infrastructure & Operations Decisions (Draft)

**Status:** Proposed (`PENDING` owner decisions before `M1-001` / `M6`)  
**Date:** 2026-12-27  
**Task:** `M0-006`

## Context

[ADR-0002](ADR-0002-toolchain-and-infrastructure.md) pinned the local development stack (`uv`, Python `3.12.14`, Django `5.2 LTS`, DRF, Psycopg `3`, local PostgreSQL `18.7`). Production, CI, storage, email, pooling, and recovery decisions remain open.

## Decisions Required

| Area | Options / Questions | Status |
|---|---|---|
| **CI & Prod PostgreSQL major version** | Align on PG `18.x` (matching local dev) vs `17.x`/`16.x`; Docker Compose image pin | `PENDING` |
| **Node.js LTS pin** | Pin exact LTS major for `frontend/` & CI (local machine has Node `24.15.0`) | `PENDING` |
| **Connection pooling** | Direct PostgreSQL connections vs PgBouncer transaction pooling (must verify `set_config(..., true)` & `CONN_MAX_AGE=0` under pooler) | `PENDING` |
| **Private object storage & malware scan** | S3-compatible provider, bucket privacy, MIME/size limits, quarantine & AV scan, signed download TTL | `PENDING` |
| **Transactional email adapter** | Provider (SES/Postmark/Resend/SMTP) for invitations & password resets; bounce/redaction rules | `PENDING` |
| **Hosting, TLS & secrets** | Cloud host, reverse proxy/TLS termination, secret manager, private DB network | `PENDING` |
| **Observability & alerting** | Log aggregation, metrics, alerts on 5xx, locks, outbox age, job failures, backup freshness | `PENDING` |
| **Backup, PITR, SLO, RPO, RTO** | Retention window, automated PITR backup verification, target RPO/RTO & monthly budget | `PENDING` |
