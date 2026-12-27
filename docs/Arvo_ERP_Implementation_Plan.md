# Arvo ERP — Implementation Plan
**Proposed execution companion v1.0 | Distribution-first | Backend-first**

## 1. Authority and use
This is a task-level implementation companion, not a replacement for the approved root plan.md or AGENTS.md. It contains proposed tasks, estimated sequence, dependencies and acceptance gates. It does not claim code, migrations or tests exist. Inspect the repository first, reconcile this companion with plan.md and existing docs, and get decisions on conflicts before coding. Preserve existing working files. AGENTS.md is the only maintained coding-agent instruction file.

References:
- [Arvo ERP Master Architecture](https://chatgpt.com/library?file_id=libfile_1177c71165d0819197b71497bc8eff5c&account_id=personal)
- [Arvo ERP Database Design](https://chatgpt.com/library?file_id=libfile_24ec01407ec88191b315593cf7fd0a0e&account_id=personal)
- [Existing 07-implementation-plan.md](https://chatgpt.com/library?file_id=libfile_b6dc83ee7fe8819199c6fc7f115a9feb&account_id=personal)
- [Existing AGENTS.md](https://chatgpt.com/library?file_id=libfile_4f3a8c2763dc81918cf80215b04093af&account_id=personal)
- Companion: Arvo_ERP_System_Design_and_Folder_Structure.md.

## 2. Scope baseline
V1: Indian building-material distribution/wholesale, one legal accounting entity per organization, scoped branches/warehouses, approved industry templates, stock and finance integrity, manually supported file migration/imports, validated Indian GST scenarios. Initially INR only. Retail is a later re-estimated phase. Native mobile, arbitrary custom entity/workflow builders, AI/RAG, live Tally/SAP integrations, manufacturing, HR/payroll, bank feeds and microservices are outside V1 until expressly approved. The 131 proposed tables include 79 recovered blueprint tables plus proposed support and deferred tables. Implement only necessary accepted models for each milestone.

Core stack: Python 3.12+ (pin compatible version in M0), Django 5.2 LTS, DRF, PostgreSQL, Next.js App Router/React/TS/Tailwind, Docker Compose. PostgreSQL durable jobs/outbox; no mandatory Redis/Celery/Kafka/OpenSearch. Choose supported compatible exact versions and lockfiles after M0 spike. Use real PostgreSQL (not SQLite alone) for transaction/RLS tests.

## 3. Required project artifacts
| Artifact | Location (proposed; reuse existing paths) | Owner/reviewer |
|---|---|---|
| Authoritative plan and acceptance | plan.md, docs/07-implementation-plan.md | product owner / engineering |
| Agent engineering contract | AGENTS.md | engineering |
| Requirement specification | docs/requirements/ | owner / pilot users |
| Decisions | docs/architecture/adr/ | engineering + CA or tax/provider reviewer as needed |
| Physical schema design | docs/database/ | backend |
| Migration authority | backend/apps/*/migrations/ | backend review |
| API schema (generated and verified) | docs/api/openapi.yaml | backend + frontend |
| Design system and screens | docs/ux/ | frontend + user reviewers |
| Test and release evidence | docs/testing/, docs/releases/ | engineering / QA / owner |

### Mandatory per-feature workflow
1. REQUIREMENT: requirement ID, persona/permissions, business scenario, negative paths, dependency and acceptance.
2. DESIGN: entities, types, relationships, tenant FK/RLS, states, constraints, indexes, transactional use case, draft API/error contract, test plan. Obtain unresolved policy decisions.
3. BACKEND: reviewed migrations on real PostgreSQL, services, selectors, serializers/views, permissions, idempotency, events and audit as applicable.
4. TEST: exact commands and results, positive/negative, cross-tenant, concurrency, failure injection and replay/reconciliation as relevant. Do not skip failed tests.
5. CONTRACT GATE: actual OpenAPI generated from code; endpoint behavior verified including permissions, decimal/date, errors/pagination. Type generation only after schema review; store evidence.
6. FRONTEND: implement role/scoped menu and corresponding UI using verified API; loading/empty/error/denied/stale/processing/success states. Neutral scaffold exception M1 only.
7. INTEGRATION: actual PostgreSQL/backend + web E2E; accessibility, scope switching, responsive flows, business reconciliation.
8. RELEASE GATE: evidence reviewed, no critical unresolved failure, migrations/backout and rollout notes. Move to next milestone only with criteria met.

A backend or external provider blocker leaves related UI feature pending. Do not substitute disconnected mock dashboards or fabricated auth/tax/financial successes. Use isolated synthetic test data only.

## 4. Milestone sequence and planning estimate
Indicative inherited baseline for a 2–3 engineer team: M0 3w, M1 5w, M2 5w, M3 9w, M4 8w, M5 5w, M6 5w = ~40 weeks. This is a historical planning estimate, not a commitment or solo developer estimate; review after discovery and technical spikes. M7 re-estimate separately. Size each sprint after approved prerequisites.

| Milestone | Prerequisite | Backend scope | UI after corresponding contract gate | Gate |
|---|---|---|---|---|
| M0 | Prior design | Requirements + test-only spikes | User workflow sketches only | Approved scope/ADRs, spikes + fixtures |
| M1 | M0 | Foundation/identity/masters/config | Neutral shell, then real login/setup/master screens | Two isolated configured tenants |
| M2 | M1 | Stock/GL/posting, quick buy/sell, settlement | Core transaction forms and reports | Golden trace reconciles, idempotent |
| M3 | M2 | Full distributor workflows | Order, procurement, warehouse, returns | Partial/reversal/full fixture recon |
| M4 | M3, CA/provider decisions | Tax + finance reporting/period control | Tax queues, invoices and reports | Reviewed scenarios/sandbox and failure cases |
| M5 | M4 | Import/recon, reporting, onboarding, demo | Import, exports, responsive field flows | Representative customer completes tasks |
| M6 | M5 | Hardening, performance, restore, release | Accessibility and pilot fixes | All signed gates; supervised pilot |
| M7 | M6 + separate approval | Retail; further scope separate | POS; approved native proposal later | Retail/device acceptance |

## 5. M0 — Discovery, decisions and design validation

Do not initialize production applications before completing prerequisite M0 design work. A disposable proof-of-concept for database isolation and posting is permitted; label it a spike, not finished code.

| Task ID | Deliverable | Completion evidence |
|---|---|---|
| M0-01 | Interview 2 representative distributors and a retail candidate; list typical quantities, SKU/UOM variants, branches, transaction volumes, workflows and exceptions | Signed product scope, sample anonymized quotation/PO/GRN/invoice/return/payment, success metrics and unsupported list |
| M0-02 | Organization/legal entity, GST profile, branch and warehouse boundaries, staff/owner identities, roles/approval matrix | Tenancy and auth ADR; permission/scope matrix, clear tax registration model |
| M0-03 | CA-approved accounting policy design | Chart of accounts and mappings, cost rounding/moving average/returns, negative stock, GRNI/variance, revenue/COGS/interim account timing, credit limits and advances/refunds, fiscal close, opening balances |
| M0-04 | Tax legal and sandbox readiness | Approved case list, effective dates, invoice numbering, IRN/EWB eligibility, candidate provider access/budget/sandbox and unsupported flows; unresolved items held out |
| M0-05 | PostgreSQL RLS and tenant FK prototype | Non-owner runtime role, missing tenant deny, cross-tenant composite FK reject, safe pooled connection reuse/worker context; actual test results |
| M0-06 | Posting/locking/evidence prototype | Decimal-only, balanced journal, atomic stock movement + journal + outbox, linked reversal, idempotency, concurrent reserve last stock; real test results |
| M0-07 | Design golden fixture | Deterministic opening, purchase, quote/order, reserve, dispatch, invoice, partial payment, return and correction; exact expected stock/value/GL/AR/AP, CA-reviewed |
| M0-08 | Toolchain/infra ADRs | Python/Node/Postgres/Django/DRF lock plan, object storage, worker lease/retry, auth and deployment; sizing/budget, secure secrets |
| M0-09 | Initial domain/API/screen acceptance | Schema subset and ERD, table ownership, command states/errors, workflow sketches and test IDs; decisions synchronized to plan.md |

M0 gate: signed requirements and ADRs, prototype evidence (not implementation claims), anonymized inputs, golden fixture expected results, supported pilot boundary, test plan and blocker log. Missing accounting decisions can block M2; missing core tenant decisions block M1. Do not invent a policy to bypass a gate.

## 6. M1 — Foundation and configurable workspace

| Task ID | Dependencies | Work | Test/evidence |
|---|---|---|---|
| M1-01 | M0 | Inspect repo and reuse valid files. Initialize backend first: Django config, custom user before first migration, PostgreSQL Compose, environment-specific settings, env example, package lock, migrations, health/readiness, pytest, lint, CI | Clean dev start, PG migrations apply fresh, checks, secrets excluded, CI smoke |
| M1-02 | 01 | Neutral Next.js scaffold (App Router, design tokens, layout shell, generated type location, API base errors, test config). No functional invented screens/data | Build/lint/typecheck; placeholder clearly unimplemented |
| M1-03 | 01 | Identity/organizations/branches/memberships/invitations, RLS/composite FKs on tenant data, runtime vs migration DB roles | Cross-tenant reads/writes, missing scope, invite/username/password negative cases, non-owner connection role |
| M1-04 | 03 | Permissions/roles/role scope, branch and warehouse authorization, audit, auth context selection and revocation | User A cannot access tenant B or forbidden location; direct IDs/export/jobs blocked; staff owner sign in |
| M1-05 | 04 | Template registry, two approved industry packs (distribution and distinct supported config), immutable configuration versions and preview/activation, role/account preset validation, allowlisted field definitions | Invalid config rejected; menu/module changes isolated; version history; activation atomic |
| M1-06 | 04,05 | Customers/suppliers/addresses, product/category/variant, UOM/conversion, warehouse, price list/tax master metadata, import staging shell | Duplicate codes/SKU invalid, FK tenant checks, correct UOM and scoped list filters, import bad-row preview |
| M1-07 | 03–06 | Publish actual OpenAPI and verified behavior (auth/workspace/roles/config/masters) | Backend tests, schema diff, schema generated from live code, security evidence |
| M1-08 | 07 | Functional web authentication, tenant switch, owner onboarding, staff roles, template preview/activation, CRUD/master list/detail/forms | E2E real backend, sessions/tenant cache reset, disabled modules, responsive/accessibility, errors |
| M1-09 | 08 | Gate review, docs/migration notes/evidence | Two real synthetic test tenants with different menus and role grants; all negative tests pass; no hardcoded IDs |

Important: owner/staff authentication method decided in M0. Use least privilege, server-side active membership tenant validation, explicit branch/warehouse grants. Bootstrap identity access must not grant cross-tenant business-data access.

## 7. M2 — Transaction engine and quick flows

| Task ID | Dependencies | Work | Test/evidence |
|---|---|---|---|
| M2-01 | M1 | Inventory balances by tenant/warehouse/SKU; immutable movement/reservation; approved unit conversion and costing, opening posting | Ledger replay, balance projection, concurrent last stock; no negative stock in V1 |
| M2-02 | 01, M0 accounting | Chart/accounts control, fiscal periods, immutable journals/lines, balanced posting checks and locks, mapping versions | Imbalance/closed period rejection; journal balance and reverse; post vs close race |
| M2-03 | 01,02 | Posting coordinator, idempotency keys and unique typed sources, outbox, durable jobs with lease/retry/inbox, audit, linked reversal | Duplicate key exact replay / mismatch 409; transaction rollback failure; worker crash/retry; ledger unchanged |
| M2-04 | 03 | Quick purchase creating typed receipt and bill through real domain services; stock in + AP/GRNI arrangement, approved tax only | Golden quantity/value and accounts; repeat-safe, received/billed limits, rollback |
| M2-05 | 03 | Quick sale creating typed sales/delivery/invoice, stock out + AR/revenue/COGS/interim policy | Server totals, credit, stock checks, idempotency; blocked tax beyond approved scope |
| M2-06 | 04,05 | Incoming/outgoing payment, typed open items and allocations, aging, unapplied payments per approved policy, stock/trial balance reports | Payment cannot exceed permitted availability/outstanding; wrong party/currency denied; linked allocation reversal |
| M2-07 | 01–06 | Contract review: actual commands, lists, reports, idempotency/version errors, authorization | All real PG tests + OpenAPI examples from actual responses |
| M2-08 | 07 | Functional UI: stock lookup, quick purchase/sale, draft/submit/payment, receipt print only supported, trial balance/aging | AT-E2E-01, real backend and DB, user can finish quick purchase and sale |
| M2-09 | 08 | Gate: exact expected quantity, inventory value, journals, AR, AP and trial balance | Signed golden test result; no fake external GST registration |

Use positive money amount Decimal strings at API. Stock reservations, credit and finance decisions are transactionally consistent, never Redis cache projections. Do not call provider while holding row locks. Keep each domain transaction within one PostgreSQL DB.

## 8. M3 — Complete distribution workflows

| Task ID | Depends | Work | Acceptance |
|---|---|---|---|
| M3-01 | M2 | Quotations, order confirmation, price list/discount/freight/credit snapshots, optimistic version | Price/credit unauthorized, stale version conflict |
| M3-02 | 01 | Reserve stock line/warehouse, partial cancellation, available calculation | No oversell; partial release/expiry policy |
| M3-03 | M2 | Requisition/approval, PO and line pricing, tolerances | Approval separation; over-PO reject |
| M3-04 | 03 | Partial GRN and supplier bill matching, GRNI/PPV/returns policy | No over-receipt/duplicate bill; partial match and proper valuation |
| M3-05 | 02 | Dispatch/pick, partial delivery, invoice linkage and legal placeholder gate | No over-issue/invoicing; receipt/date states; supported scope only |
| M3-06 | 04,05 | Transfers, stock adjustments/counts, sales returns and credit notes, purchase returns/debit notes | Linked immutable source; damage/cost policy; closing-period restrictions; no negative stock |
| M3-07 | all | Consistent state derivation, approved workflow profiles, charge/rounding mappings, order/stock/report selectors | Multi-line partial transaction fixture, failed approval, stale document and retry tests |
| M3-08 | 07 | Backend gate and generated contract | Actual endpoint responses, tested progress and states |
| M3-09 | 08 | Quotation/order screens, purchase/GRN, dispatch/invoice, warehouse tasks, return/adjustment and approvals | E2E partial flows, scoped export/approval, receipt issue |
| M3-10 | 09 | Gate review complete distributor fixture and representative anonymized sample | All quantities/GL reconciled; legal unsupported cases blocked |

## 9. M4 — Finance and validated Indian tax

| Task ID | Depends | Work | Acceptance |
|---|---|---|---|
| M4-01 | M3, CA signoff | TB, P&L, balance sheet, AR/AP aging, GRNI and delivered-not-invoiced reports, period closure/reversal | CA-approved expected ledgers; reports from posted entries, not drafts |
| M4-02 | 01, tax ADR | Effective-dated GST rules for approved treatment (HSN, RCM/ITC as reviewed), document snapshots, numbered invoice, GSTR preparation exports | Golden legal examples and rejection of unsupported cases; legal review |
| M4-03 | 02, provider sandbox approved | Provider adapter interface + mock then actual approved sandbox IRN/EWB, number reserve, status lookup/cancel | Provider eligibility and evidence; no fake IRN; request hash and attempt records |
| M4-04 | 03 | State machine failure injection: timeout, UNKNOWN, rejected, registered-not-posted, cancel/reconcile, dispatch gating | No blind retries; recover provider status; no bypass of legally required workflow |
| M4-05 | 01–04 | Contract and backend gate | Actual tests/reports, schema, CA and approved provider results |
| M4-06 | 05 | Finance dashboard, report filters/drilldown, tax pending/action and invoice A4 print, reconciliation | Print and export review, accessible reason/status and no unsupported success |
| M4-07 | 06 | Gate | CA reviewed accounting and tax cases, actual approved sandbox evidence; unsupported tax/production calls blocked |

Tax/legal implementation may be conditional or explicitly blocked by provider access. Do not issue live tax API calls, auto-file GST returns or assume e-invoice eligibility from hardcoded flags.

## 10. M5 — Migration, reports, onboarding and responsive UI

| Task ID | Work | Acceptance |
|---|---|---|
| M5-01 | CSV/XLSX and supported Tally file mapping, upload/staging/validation/error downloads, preview, opening balances via approved posting | Duplicate/import invalid rows handled, reconciliation before commit, import and replay evidence |
| M5-02 | Authorized report/dashboard selectors, scoped async export/PDF, object storage, file scanning and manual share | Scope tested throughout worker/download; export totals reconcile |
| M5-03 | Contract gate for imports, files, reports and jobs | Real endpoints, job state/expiry/errors; no unsafe direct object access |
| M5-04 | Real onboarding, accessible responsive flows, draft/errors/help, mobile web stock/field sale/approval, manual scan fallback | Pilot users complete defined tasks on phone and desktop; no offline posting |
| M5-05 | Public marketing/demo with isolated synthetic tenants/files, report print/layout | No production private data in public examples or SEO metadata |
| M5-06 | Gate | Representative users can onboard/import/first transaction/report/export and reconcile; demo isolation proved |

## 11. M6 — Release and pilot hardening

| Task ID | Work | Evidence |
|---|---|---|
| M6-01 | Dependency/secret/security scans; auth rate limits, credential/session/cookie handling, scopes, RLS and object ACL tests | Security report, no unresolved critical/high risk per signed gate |
| M6-02 | Performance profile defined from interviews; concurrent reserve/post, query plans, N+1, jobs backlog; load with representative SKU/ledger dataset | Measured p95, error rates, resource use from documented hardware, regressions fixed |
| M6-03 | TLS, production settings, secure secrets, logging redaction, metrics/alerting, health checks, backup/PITR, staging restore | Actual restore/reconciliation, RPO/RTO measured, operational runbook |
| M6-04 | Fresh and upgrade migrations, additive deploy, rollback plan, acceptance suite and browser/mobile accessibility | CI results/migrations schema diff, observed test evidence |
| M6-05 | External queue recon, approved rollout, up to 3 supervised eligible businesses | Pilot criteria and CA/provider approval, incident owners, recorded feedback |
| M6-06 | Release gate | No critical defects/unexplained stock or GL variance; restore evidence; legal scope verified, rollback documented and signed release |

M7 retail: signed scope incl checkout, shift/receipt/returns, single warehouse, manual cash/card/UPI capture, tested printers and supported tax. Reuse same posting services. Native app and AI remain separate decisions; do not assume M7 automatically approves them.

## 12. Dependencies and schema rollout

| Rollout | Candidate entities (names in companion database dictionary) |
|---|---|
| M1-identity | users, organizations, memberships, invitations, branches, roles, permissions, user_roles, audit_logs |
| M1-config | module_registry, business_templates, configuration_versions, organization_modules, custom_field_definitions, organization_settings |
| M1-masters | customers, suppliers, products, product_variants, categories, UOM, conversions, addresses, warehouses, prices, staging metadata |
| M2-inventory | stock_balances, stock_movements, stock_reservations, approved adjustment foundations |
| M2-finance | accounts, fiscal_years/periods, mappings, posting_records/source links, journal entries/lines, open_items, payments/allocations |
| M2 quick transactions | minimal typed PO/receipt/bill, order/delivery/invoice and necessary line tables |
| M3 distribution | expand same models for partial flows, requisitions, match links, returns, credits/debits, transfers/counts and approvals |
| M4 tax | approved registrations, tax codes/rates, document tax components, external tax docs/attempts, reports |
| M5 imports & docs | staged rows/mappings, documents/versions/links, reconciliation/export records, scoped notification support |
| Future | advanced lots/serials, automation/custom entities, SaaS billing, AI, manufacturing/HR/POS etc. |

Resolve cross-app FK cycles with separate additive reviewed migrations; this list is logical dependency order, not literal migration file order. Earliest needed support tables may be placed earlier if a use case requires them. Do not create all 131 tables up front. Each T table has organization_id, composite FK and RLS; no migration grants runtime bypass. Verify actual schema against data dictionary and constraints.

## 13. Testing and acceptance matrix
| Test ID | Target | Expected |
|---|---|---|
| T-TEN-01 | Two tenant list/detail/create/write/delete/exports/jobs | Access denied or scoped result; cross-tenant FK rejected |
| T-TEN-02 | Branch/warehouse grants, multiple roles, expired membership | Denial even for direct API IDs; no stale cache data |
| T-TEN-03 | Non-owner DB role + missing context + pool reuse | Fail closed, tenant context cleared at transaction end |
| T-INV-01 | Concurrent reserves for 10 units, order A/B request 7 each | Accepted total <=10; rejected remainder according to approved policy |
| T-INV-02 | Receipt/issue/transfer/return adjustment + replay | Balances and value match ledger; posted moves immutable |
| T-FIN-01 | Balanced vs unbalanced entry, invalid account, closed period | Only balanced supported open-period entry posts |
| T-FIN-02 | Source repeated, partial payment, wrong party, excess allocation | No duplicate GL/stock; reject invalid allocations |
| T-FIN-03 | Reversal and partial flow reconciliation | Original intact, linked reversal / correct remaining values |
| T-TXN-01 | Fault after inventory write before journal commit | All domain writes rolled back |
| T-IDEM-01 | Retry same key / new hash / crash after commit | Same authorized result; changed hash yields conflict |
| T-JOB-01 | Worker lease expiry, duplicate delivery, tenant access | Idempotent action, no data leak, recovery/dead queue |
| T-TAX-01 | Approved GST sandbox, UNKNOWN, registered-not-posted | Correct state, reconciliation, tax requirement cannot be bypassed |
| T-MIG-01 | Staged bad import or opening mismatch | No silent mutation; row errors/recon evidence |
| T-UI-01 | Session expired, tenant switch, denied, stale, API failure, loading | Correct UI states, no invented data/success |
| AT-E2E-01 | Quick receipt -> order/dispatch/invoice -> payment | Expected stock, GL and aging reconciled in actual PG |
| AT-E2E-02 | Full partial distributor fixture incl return/credit | Correct document links, values and quantities; rollback/authorization |
| AT-OPS-01 | Backup restore + migrations upgrade | Restore in isolated env, recon passes, RPO/RTO captured |

Exact numerical fixture depends on M0 accounting approval. Use deterministic tests for cost and rounded amounts, do not assert approximate floating-point values. Tests against mocked provider alone do not verify sandbox integration. No UI reports based on fake figures.

## 14. CI and local verification (commands to wire, not executed here)

Backend from backend/ with locked dependencies and test PostgreSQL:
```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --plan
pytest -q
ruff check .
```
In appropriate development/test environment apply migrations after review, test fresh/upgrade and restricted tenant DB role. Generate OpenAPI using drf-spectacular command configured in project, e.g. `python manage.py spectacular --file ../docs/api/openapi.yaml --validate`; review actual schema/API behavior and prevent unexpected schema drift. Do not generate schema from invented routes.

Frontend from frontend/ after defining corresponding npm scripts:
```bash
npm ci
npm run lint
npm run typecheck
npm run test
npm run build
npx playwright test
```
CI runs dependency/security/secret scans; PostgreSQL service and migration test; backend tests; generated contract review; frontend build/typecheck/test; end-to-end with real backend/PG; evidence artifact. Run only configured commands; report failures/missing infra. Smoke health/readiness and restore in staging. Unapproved external payments, tax or production deploy forbidden.

## 15. Definition of done and coding-agent task template

Every task records requirement ID, milestone, dependencies, affected models/modules, SQL constraints/locks, service state transitions, endpoints and errors, permissions and negative cases, frontend states (if backend gate passes), migration/backout, tests and actual command results, existing implementation inspected, open risks, next smallest task.

Suggested file or issue evidence:
```text
Task ID / requirement:
Approved inputs and scope:
Repository inspected / files to change:
Design choices / ADR references:
Migration and rollback:
Backend implementation status:
Unit / PG / isolation / concurrency evidence:
Verified OpenAPI and endpoint results:
Frontend implementation status:
E2E / accessibility:
Release gate: PASS / BLOCKED / NOT RUN
Blockers and next task:
```
Respect AGENTS.md clean-code and file header rules, no dead code, no undocumented contract change, no unapproved dependency or second backend, no broad deletion or destructive action. Do not mark gate PASS without evidence. Update root plan.md and docs only after approving changes; this companion is not a second authority.

## 16. Starting task for a coding agent
Start M0-01, not M1 or all models. Inspect root plan.md, AGENTS.md and docs. Summarize existing files/status without guessing unimplemented features; list M0 open decisions, required samples and acceptance checks. Produce M0 implementation/spike checklist and proposed ADRs, flag missing decisions. Do not run production operations or initialize all apps. After M0 approval, proceed to M1-01 backend scaffold, then M1-02 neutral frontend scaffold, then identity/RLS modules in order.
