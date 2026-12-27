# Arvo ERP — Authoritative Master Plan (`plan.md`)

**Status:** M0 In Progress (Gate: `BLOCKED` pending business/CA/tax signoffs, isolated PG 18.7 spike credentials, and owner confirmation of `D-010`/`D-011`)  
**Updated:** 2026-12-27  
**Authority:** This file and approved ADRs under `docs/architecture/adr/` govern scope, task IDs, and release gates. Companion docs under `docs/` are design proposals until promoted by ADR or gate approval. Coding rules live solely in root [AGENTS.md](AGENTS.md).

## 1. Decision Register (2026-12-25; updated 2026-12-27)

| ID | Decision | Status | Reference |
|---|---|---|---|
| D-001 | Canonical layout: `backend/common/` and `frontend/src/` (`docs/testing/evidence/`, `docs/releases/`) | APPROVED | [ADR-0001](docs/architecture/adr/ADR-0001-canonical-layout-and-conventions.md) |
| D-002 | Authoritative task IDs: `M0-001` scheme (companion `M0-01` IDs mapped below) | APPROVED | ADR-0001 |
| D-003 | API error envelope: `error_code`, `message`, `field_errors`, `request_id` | APPROVED | ADR-0001 |
| D-004 | `AGENTS.md` §11 comment rule (one 10–15 word header comment only) overrides Ponytail `shortcut:` comments; preserve mandatory framework/tooling annotations | APPROVED | ADR-0001 |
| D-005 | Hybrid class-based / function-based coding style per `AGENTS.md` §5.1 | APPROVED | AGENTS.md §5.1 |
| D-006 | Toolchain: `uv`, Python `3.12.14`, Django `5.2 LTS`, DRF, Psycopg `3`, local PostgreSQL `18.7` (subject to verified compatibility & lockfiles); UI stack: `shadcn/ui`, Tailwind CSS, TanStack Query, React Hook Form, Zod | APPROVED (verify) | [ADR-0002](docs/architecture/adr/ADR-0002-toolchain-and-infrastructure.md) |
| D-007 | Auth: Django HttpOnly cookie sessions, CSRF protection, owner email login, org-scoped staff username login, secure password reset | APPROVED (baseline only; detailed security policy items pending signoff) | [ADR-0003](docs/architecture/adr/ADR-0003-authentication-and-session.md) |
| D-008 | Disposable M0 spikes only in `spikes/m0/` against an explicitly isolated DB and restricted runtime role; do not access unrelated DBs or start Docker unrecorded | APPROVED | [ADR-0004](docs/architecture/adr/ADR-0004-tenancy-rls-and-worker-roles.md) |
| D-009 | Accounting policies, costing rules, tax eligibility, golden fixture, and CA approval remain pending; synthetic spike fixtures do not approve policy | PENDING | M0-003, M0-007 |
| D-010 | Provisional early `backend/` bootstrap (`backend/pyproject.toml`, `backend/uv.lock`, `apps.identity` + `0001_initial.py`, `docs/api/openapi.yaml`) created prior to M0 gate and live PG 18.7 verification; `docs/api/openapi.yaml` is NOT a verified API contract until real PG tests pass | PENDING OWNER CONFIRMATION | [ADR-0002](docs/architecture/adr/ADR-0002-toolchain-and-infrastructure.md), [m0-006](docs/testing/evidence/m0-006-compatibility.md) |
| D-011 | In-repo authority note: external `docs/07-implementation-plan.md` is absent from repo; `plan.md` and accepted ADRs govern scope until imported and reconciled | RECORDED (pending import/supersession decision) | [AGENTS.md](AGENTS.md) §1 |
| D-012 | Owner directed continuing into Phase 1 (`M1-01` infra scaffolding) while M0 signoffs and live PG 18.7 verification remain tracked as `BLOCKED` | IN PROGRESS (infra only; no M1 business posting before M0 signoffs) | [compose.yaml](compose.yaml), [ci.yml](.github/workflows/ci.yml) |

## 2. Product Scope Baseline

- **V1:** Multi-tenant Indian building-materials distribution and wholesale ERP, one legal accounting entity per organization, scoped branches/warehouses, two approved versioned templates, identity/RBAC, masters, stock, procurement, sales, finance, approved Indian GST cases only, staged CSV/XLSX/Tally file imports, reports, responsive web UI, isolated synthetic demo.
- **Deferred (requires separate ADR & approval):** Retail POS (`M7`), native mobile (React Native/Expo candidate), AI/RAG, arbitrary custom entities/workflow builders, live Tally/SAP, HR/payroll, manufacturing, multi-currency, bank feeds, independent FastAPI, Redis/Celery/Kafka/OpenSearch.
- **Schema rule:** Companion database design lists 131 proposed tables (79 baseline + 52 supporting; 10 global + 121 tenant-owned; 13 deferred `L`, 105 unconditional V1). Never migrate all 131 tables up front; migrate approved milestone subsets only.

## 3. Mandatory Backend-First Lifecycle

Every milestone and feature follows: `Requirement -> Domain/DB Design -> Backend Implementation -> Backend Tests (real PG) -> Verified OpenAPI Contract Gate -> Functional Frontend -> Integration/E2E -> Release Gate`. No M1 business feature work begins until the M0 acceptance gate passes.

## 4. M0 Task Register (Canonical `M0-001` IDs)

| Canonical ID | Companion Ref | Deliverable | Status | Blocking Dependency |
|---|---|---|---|---|
| `M0-001` | `M0-01` | Discovery interviews (2 distributors + 1 retail candidate), anonymized samples, pilot metrics, signed V1 scope, 2nd industry template | `BLOCKED` | External business inputs; draft [m0-001](docs/requirements/m0-001-discovery-and-scope.md) |
| `M0-002` | `M0-02` | Tenancy, auth ADR, RBAC/maker-checker matrix, org/branch/warehouse & GST registration boundary | `PARTIAL` | `ADR-0003` baseline authored (`2026-12-27`, policy items pending); draft [m0-002](docs/requirements/m0-002-rbac-and-gst-boundary.md) |
| `M0-003` | `M0-03`, `M0-07` | CA-approved accounting/costing policies & exact Decimal golden accounting fixture | `BLOCKED` | Qualified CA review & signoff; draft [m0-003](docs/requirements/m0-003-accounting-policy-draft.md) + synthetic `spikes/m0/golden_fixture.py` |
| `M0-004` | `M0-05` | Disposable PostgreSQL 18.7 RLS, composite FK, non-owner role, bootstrap & worker dispatcher spike | `PASS (spike)` | Live PG 18.7 verified (`spikes/m0` 6/6 + backend RLS 4/4) — [m0-004-005-live-pg.md](docs/testing/evidence/m0-004-005-live-pg.md) |
| `M0-005` | `M0-06` | Disposable Decimal posting, locking, idempotency, rollback, immutability & concurrency spike | `PASS (spike)` | Live PG 18.7 verified (`spikes/m0` 7/7 + unit 6/6) — [m0-004-005-live-pg.md](docs/testing/evidence/m0-004-005-live-pg.md) |
| `M0-006` | `M0-08` | Toolchain compatibility, `uv.lock`, version pinning & infrastructure ADRs | `PARTIAL` | Both `spikes/m0/uv.lock` and provisional `backend/uv.lock` exist (`D-010`); draft [ADR-0005](docs/architecture/adr/ADR-0005-infrastructure-decisions-draft.md); live PG 18.7 pending |
| `M0-007` | `M0-04` | Tax eligibility, approved Indian GST cases, invoice numbering & IRN/EWB provider sandbox | `BLOCKED` | Legal/tax review + sandbox access/budget; draft [m0-007](docs/requirements/m0-007-gst-compliance-checklist.md) |
| `M0-008` | `M0-09` | V1 table subset, FK phase-order fixes, state enums, error catalogue & acceptance criteria | `PARTIAL` | [v1-schema](docs/database/v1-schema-and-phase-order.md) + [error-catalogue](docs/api/error-catalogue.md) validated; conditional tables pending `M0-001`/`003` |
| `M0-009` | M0 gate | M0 gate signoff and readiness review before `M1` | `BLOCKED` | Checklist: [m0-gate-checklist](docs/releases/m0-gate-checklist.md) (`M0-001`–`M0-008`, `D-010`, `D-011`) |

## 5. High-Level Milestone Sequence (M1–M7)

| Milestone | Scope | Gate |
|---|---|---|
| `M1` | Backend scaffold (`backend/`), neutral web scaffold (`frontend/`), identity/tenancy/RLS/RBAC, audit, versioned templates, masters, import staging | Two isolated configured tenants, negative access & RLS tests, verified OpenAPI, real UI |
| `M2` | Stock ledger/reservations/costing, COA/periods/journals/posting/outbox/idempotency, quick purchase/sale, payment/allocations, core reports | Exact stock/value/GL/aging reconciliation, concurrency & rollback tests, `AT-E2E-01` |
| `M3` | Quotes/orders/credit/partial fulfillment, requisition/PO/GRN/3-way match/variance, dispatch/invoice, returns/credit/debit notes, transfers/counts/adjustments | Partial/concurrency/reversal tests, full distributor fixture reconciles |
| `M4` | TB/P&L/BS/aging/GRNI/interim reports, period close/reversal, approved GST rules, mock + approved sandbox IRN/EWB, failure states, print/export | CA/tax/provider approvals, `UNKNOWN`/reconciliation evidence |
| `M5` | CSV/XLSX & Tally file staged imports, opening postings/recon, async exports, onboarding, responsive mobile web, isolated synthetic demo | Representative user completes flows; demo isolation verified |
| `M6` | Security/secret/dependency scans, load benchmark, TLS/monitoring/backup/PITR restore, rollback drill, supervised pilot (up to 3 businesses) | Zero critical defects or unexplained variance; measured RPO/RTO; signed release |
| `M7` | Retail POS (re-estimate separately); native mobile & AI require separate ADRs | Retail/device acceptance; reuses ledger services |

Historical planning baseline: ~40 weeks for a 2–3 engineer team (`M0`–`M6`); not a commitment or solo estimate.

## 6. Known Schema Phase-Order Inversions to Resolve in `M0-008` / `M1`

1. Omit deferred `stock_batches` FK (`batch_id`) from V1 `stock_movements` and `goods_receipt_items`.
2. Break `documents <-> document_versions` 2-node FK cycle via additive migration for `current_version_id`.
3. Sequence `warehouses` before `user_roles.warehouse_id` FK (or add FK in additive migration).
4. Sequence or defer nullable FKs for `products.default_tax_code_id`, `F-doc`/`L-doc`/`H-doc` tax/sequence references (`tax_registrations`, `tax_codes`, `document_sequences`), `stock_reservations.sales_order_item_id`, and `import_batches` / `delivery_confirmations` / `tax_reporting_exports` / `reconciliation_runs` → `documents`.
5. Resolve `supplier_bills` fiscal-year uniqueness column, `stock_balances` value/zero-qty check, `organization_settings` composite unique rule, and 5 conditional V1 tables (`delivery_reservation_allocations`, `journal_drafts`, `journal_draft_lines`, `support_access_grants`, `notification_deliveries`) plus `delivery_confirmations`, `document_access_grants`, `plans`, `subscriptions`, and `password_reset_requests`.

## 7. Open Blockers Requiring Owner / CA / Legal Action

- **Isolated DB access (`M0-004`, `M0-005`, `M0-006`):** Provision isolated spike database and roles on PostgreSQL 18.7 and supply connection URLs via environment variables (never committed).
- **Business inputs (`M0-001`):** Distributor interviews, anonymized samples, pilot volumes/KPIs, and selection of the 2nd approved template.
- **Accounting (`M0-003`):** Qualified CA approval of COA, mappings, costing/rounding, GRNI/PPV, COGS/revenue timing, credit limits, advances/refunds/overpayments, period close, opening balances, and golden fixture.
- **Tax (`M0-007`):** Approved GST treatments, numbering scope, IRN/EWB eligibility, provider sandbox credentials/budget, statutory retention.
- **Security & Infra (`M0-002`, `M0-006`):** Complete RBAC/maker-checker matrix, MFA/lockout/session-TTL rules, break-glass support workflow, Node LTS pin, hosting, object storage + malware scan, email adapter, pooling mode (PgBouncer vs direct), backup/PITR/SLO/RPO/RTO targets.
- **Governance & Gate Decisions (`D-010`, `D-011`):** Explicitly confirm whether the early `backend/` + `0001_initial.py` + `docs/api/openapi.yaml` bootstrap (`D-010`) is an approved pre-gate exception (versus hold/revert), and whether to import the external historical `docs/07-implementation-plan.md` or formally supersede it with `plan.md` (`D-011`).
