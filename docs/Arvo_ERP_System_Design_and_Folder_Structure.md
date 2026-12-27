# Arvo ERP — System Design, Low-Level Design and Repository Structure
**Proposed v1.0 | Django + DRF + PostgreSQL + Next.js**

Use together with Arvo_ERP_Implementation_Plan.md, [Master Architecture](https://chatgpt.com/library?file_id=libfile_1177c71165d0819197b71497bc8eff5c&account_id=personal) and [Database Design](https://chatgpt.com/library?file_id=libfile_24ec01407ec88191b315593cf7fd0a0e&account_id=personal), as a design companion to existing plan.md/AGENTS.md. No source repository has been audited here; proposed folders are not an existing codebase. Preserve existing paths if valid, reconcile before changes. Not all proposed directories need to exist on day one.

## 1. Architectural decisions

- One Django deployment unit with multiple domain apps. Separate HTTP processes and background workers run the same code. Keep one PostgreSQL schema and atomic business operations. No microservices or second FastAPI backend in MVP. No mandatory Redis/Celery/Kafka/OpenSearch; evaluate after measured need and approval.
- Shared tenant schema: every tenant-owned record organization_id, composite tenant-consistent FKs, RLS with restricted runtime role. Global users and control-plane catalogue separated by access policies. Branch and warehouse restrictions in business selectors/services.
- Design for a distributor first, add approved industry templates and modules via versioned data, not separate code forks, runtime-generated SQL/Python or migrations per tenant.
- Thin REST views/serializers, application commands/services for write use cases, selectors for authorized reads, domain policies/business rules, models for integrity, database transactions and locks for stock/finance, outbox for after-commit jobs.
- Write and query responsibilities separated logically; not separate write/read databases or event sourcing by default. Posted ledgers immutable; projections are reconciled. All financial arithmetic Decimal/numeric. Actual tax and accounting rules require CA/provider decisions and validation.
- Next.js web and future React Native native app consume verified DRF OpenAPI. Mobile web responsive in V1. Only mobile-specific enhancement after pilot and approved ADR.

## 2. High-level system design

```mermaid
flowchart TB
  User[Browser / responsive web] --> Edge[TLS ingress / reverse proxy]
  Native[Later mobile app] -. verified API .-> Edge
  Edge --> Web[Next.js app]
  Edge --> API[Django DRF API]
  Web --> API
  API --> Context[Authentication / membership / scope]
  Context --> Reads[Selectors / read services]
  Context --> Writes[Domain commands and posting coordinator]
  Reads --> DB[(PostgreSQL)]
  Writes --> DB
  DB --> Worker[Same-code durable job worker]
  Worker --> DB
  Worker --> Providers[Approved email / tax sandbox / storage adapters]
  API --> Files[Private object storage]
  Worker --> Files
  API --> Obs[Metrics / logs / traces]
  Worker --> Obs
  DB --> Recovery[Backup / PITR]
```

Browser calls same-origin API through reverse proxy or server-side BFF if auth ADR requires it. No provider network call while holding posting locks. Private files accessed after authorization through short-lived signed links or authorized download service. Workers process committed jobs at least once, so commands and integrations must be retry-safe.

## 3. Repository layout (target state, built progressively)

```text
arvo-erp/
├── AGENTS.md                         # existing engineering contract, single authority
├── plan.md                           # existing master plan
├── README.md                         # local setup, architecture and docs navigation
├── .gitignore
├── .editorconfig
├── .env.example                      # variable names, safe test/example values, no secrets
├── compose.yaml                      # normal local dev profile
├── compose.test.yaml                 # isolated PostgreSQL test configuration
├── .github/
│   └── workflows/
│       ├── backend-ci.yml
│       ├── frontend-ci.yml
│       ├── integration-ci.yml
│       └── release-check.yml
├── docs/
│   ├── 07-implementation-plan.md     # retain approved historical file/authority
│   ├── requirements/
│   │   ├── product-scope.md
│   │   ├── role-permission-matrix.md
│   │   ├── workflow-specifications.md
│   │   └── acceptance-criteria.md
│   ├── architecture/
│   │   ├── high-level-design.md
│   │   ├── low-level-design.md
│   │   ├── module-dependencies.md
│   │   └── adr/
│   ├── database/
│   │   ├── erd.md
│   │   ├── data-dictionary.md
│   │   ├── tenancy-and-rls.md
│   │   ├── accounting-and-costing.md
│   │   └── migration-policy.md
│   ├── api/
│   │   ├── openapi.yaml              # generated only after backend verified
│   │   ├── contract-handoff.md
│   │   └── error-catalogue.md
│   ├── ux/
│   │   ├── design-system.md
│   │   ├── navigation-and-roles.md
│   │   ├── web-screen-flows.md
│   │   └── mobile-web-flows.md
│   ├── testing/
│   │   ├── acceptance-matrix.md
│   │   ├── golden-accounting-fixture.md
│   │   └── evidence/
│   ├── releases/
│   │   ├── gate-checklists/
│   │   └── release-notes/
│   └── operations/
│       ├── backup-restore.md
│       ├── incident-runbook.md
│       └── deployment-rollback.md
├── backend/
│   ├── manage.py
│   ├── pyproject.toml
│   ├── uv.lock                       # if uv is approved; use one lock system
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── config/
│   │   ├── __init__.py
│   │   ├── settings/
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   ├── local.py
│   │   │   ├── test.py
│   │   │   └── production.py
│   │   ├── urls.py
│   │   ├── api_v1.py
│   │   ├── asgi.py
│   │   └── wsgi.py
│   ├── common/
│   │   ├── __init__.py
│   │   ├── db/
│   │   │   ├── base_models.py
│   │   │   ├── tenant_context.py
│   │   │   └── constraints.py
│   │   ├── api/
│   │   │   ├── errors.py
│   │   │   ├── pagination.py
│   │   │   └── exception_handler.py
│   │   ├── security/
│   │   │   ├── request_context.py
│   │   │   └── middleware.py
│   │   └── money.py
│   ├── apps/
│   │   ├── identity/
│   │   ├── tenancy/
│   │   ├── access/
│   │   ├── configuration/
│   │   ├── masters/
│   │   ├── inventory/
│   │   ├── sales/
│   │   ├── procurement/
│   │   ├── finance/
│   │   ├── posting/
│   │   ├── taxation/
│   │   ├── workflow/
│   │   ├── integrations/
│   │   ├── documents/
│   │   ├── reporting/
│   │   ├── operations/
│   │   └── platform/                 # control plane, actual billing later
│   └── tests/
│       ├── conftest.py
│       ├── factories/
│       ├── fixtures/
│       ├── architecture/
│       ├── tenant_isolation/
│       ├── concurrency/
│       ├── transactions/
│       ├── migrations/
│       ├── contracts/
│       └── acceptance/
├── frontend/
│   ├── package.json
│   ├── package-lock.json
│   ├── next.config.ts
│   ├── tsconfig.json
│   ├── eslint.config.mjs
│   ├── postcss.config.mjs
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── public/
│   │   ├── brand/
│   │   └── icons/
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx
│   │   │   ├── globals.css
│   │   │   ├── (public)/
│   │   │   │   └── page.tsx
│   │   │   ├── (auth)/
│   │   │   │   ├── login/page.tsx
│   │   │   │   └── select-workspace/page.tsx
│   │   │   └── (workspace)/
│   │   │       └── workspace/[orgSlug]/
│   │   │           ├── layout.tsx
│   │   │           ├── loading.tsx
│   │   │           ├── error.tsx
│   │   │           ├── page.tsx
│   │   │           ├── onboarding/
│   │   │           ├── customers/
│   │   │           ├── suppliers/
│   │   │           ├── products/
│   │   │           ├── inventory/
│   │   │           ├── sales/
│   │   │           ├── purchases/
│   │   │           ├── finance/
│   │   │           ├── approvals/
│   │   │           ├── reports/
│   │   │           └── settings/
│   │   ├── features/
│   │   │   ├── auth/
│   │   │   ├── workspace/
│   │   │   ├── onboarding/
│   │   │   ├── configuration/
│   │   │   ├── access/
│   │   │   ├── masters/
│   │   │   ├── inventory/
│   │   │   ├── sales/
│   │   │   ├── procurement/
│   │   │   ├── finance/
│   │   │   ├── approvals/
│   │   │   ├── reporting/
│   │   │   └── imports/
│   │   ├── components/
│   │   │   ├── ui/                   # shared primitive components
│   │   │   ├── layouts/              # sidebar/header/workspace shell
│   │   │   ├── forms/                # generic form fields
│   │   │   ├── tables/               # generic data table + pagination
│   │   │   ├── feedback/             # errors, loading, empty/denied states
│   │   │   └── documents/            # common print/document presentation
│   │   ├── lib/
│   │   │   ├── api/
│   │   │   │   ├── client.ts
│   │   │   │   ├── errors.ts
│   │   │   │   └── generated/        # types/client from verified OpenAPI
│   │   │   ├── auth/
│   │   │   ├── query/
│   │   │   ├── validation/
│   │   │   ├── formatting/
│   │   │   └── permissions/
│   │   ├── providers/
│   │   │   ├── app-providers.tsx
│   │   │   └── query-provider.tsx
│   │   └── config/
│   │       ├── env.ts
│   │       └── navigation.ts
│   ├── tests/
│   │   ├── unit/
│   │   ├── integration/
│   │   └── e2e/
│   └── playwright.config.ts
├── infra/
│   ├── nginx/
│   │   └── arvo.conf
│   ├── database/
│   │   └── bootstrap-roles.sql       # reviewed local provisioning, no credentials
│   ├── docker/
│   ├── monitoring/
│   └── scripts/
│       ├── verify-local.sh
│       ├── backup.sh                 # implement and test before release
│       └── restore.sh                # isolated target, explicit approval
└── mobile/                          # only after native mobile ADR; do not scaffold now
```

Do not physically create empty future apps/files, duplicate configs or obsolete code. Use package initializers as necessary for imports. Existing root docs and AGENTS.md remain authoritative. `uv.lock` is a candidate only; if a valid locked environment exists, use it rather than change without approval. Next.js version-specific names/scripts verified at setup. No frontend route or generated types implied to exist.

## 4. Backend app responsibilities and dependency direction

| Django app | Owns | Public boundary |
|---|---|---|
| identity | Custom user, sessions/token adapter, password flows | authenticate user; revoke credentials |
| tenancy | Organizations, membership, branches, context | resolve membership and tenant |
| access | Roles/permissions, scoped grants | authorize action, available grants |
| configuration | Template/version/module registry, field validation | active config, preview, activate |
| masters | Party/catalog/SKU/UOM/price masters | lookup customer/supplier/product, price and conversion |
| inventory | Warehouse, stock/reservation and immutable movements | reserve/release/issue/receive/transfer/count |
| sales | Quotation/order/delivery/return documents | quote, confirm, fulfill; state rules |
| procurement | Requisition/PO/GRN/returns and matching | approve PO, receive and match |
| finance | Account/period, invoice/bill, payment/open items and GL | validate period, post journal, allocate, reverse |
| posting | Transactional orchestration and idempotency/source links | atomic cross-domain commands |
| taxation | Tax rules/snapshot/registration attempts | calculate approved tax, prepare provider workflow |
| workflow | Approved transition profiles and approvals | review/decision |
| integrations | Staging/import maps, outbox/inbox/provider adapters | enqueue committed event, validate/import |
| documents | Private document metadata and version/access | upload scan, authorized download |
| reporting | Authorized read models and async export | report selectors, export schedule |
| operations | Durable jobs, audit/security events, notifications | job claim, append audit, notify |
| platform | Administration, entitlement controls, support audit | platform-specific access; no implicit tenant admin |
| ai (later) | RAG/action request metadata | authorized cited retrieval; no automatic financial writes |

Dependency graph (direction is caller → public dependency):
```mermaid
flowchart TD
  API[DRF presentation] --> Posting[Posting orchestration]
  API --> Select[Scoped selectors]
  API --> Context[Identity / tenancy / access]
  Posting --> Sales
  Posting --> Procurement
  Posting --> Inventory
  Posting --> Finance
  Posting --> Taxation
  Sales --> Masters
  Procurement --> Masters
  Inventory --> Masters
  Finance --> Masters
  Masters --> Context
  Posting --> Context
  Posting --> Config[Configuration]
  Posting --> Jobs[Outbox / audit / jobs]
  Select --> Context
  Select --> Read[Domain read contracts]
  Config --> Context
  Jobs --> Context
```

Each domain service also enforces tenant and authorization requirements for sensitive actions; orchestration calls public contracts rather than private cross-app ORM. Use directed architecture checks (import-linter or tests) to prevent circular imports, service-to-HTTP import, domain-to-frontend, and direct cross-domain writes. For foreign key relationships across Django apps use string model references where appropriate and phased migrations; model references alone do not authorize arbitrary writes. Keep common layer minimal, no business rules from sales/finance inside generic utils.

## 5. Per-domain package example: inventory

Use the same convention for complex domains; small domains can initially have compact files instead of premature abstraction. Django package `models/__init__.py` must expose registered model classes; migration/model discovery tested. Do not have both models.py and models/ in one app. No long-lived duplicate serializers/views layouts.

```text
backend/apps/inventory/
├── __init__.py
├── apps.py
├── admin.py
├── models/
│   ├── __init__.py
│   ├── warehouse.py
│   ├── balance.py
│   ├── movement.py
│   ├── reservation.py
│   ├── transfer.py          # M3
│   └── count.py             # M3
├── domain/
│   ├── __init__.py
│   ├── constants.py
│   ├── errors.py
│   ├── costing.py
│   └── policies.py
├── services/
│   ├── __init__.py
│   ├── reserve.py
│   ├── release.py
│   ├── receive.py
│   ├── issue.py
│   └── transfer.py
├── selectors/
│   ├── __init__.py
│   ├── balances.py
│   └── movements.py
├── contracts.py              # commands/results for other apps (typed DTOs)
├── api/
│   ├── __init__.py
│   ├── serializers.py
│   ├── permissions.py
│   ├── views.py
│   └── urls.py
├── migrations/
│   ├── __init__.py
│   └── generated-and-reviewed migrations
└── tests/
    ├── __init__.py
    ├── test_models.py
    ├── test_costing.py
    ├── test_reservation_service.py
    ├── test_movement_service.py
    ├── test_permissions.py
    └── test_api.py
```

Layer responsibilities:
- `models/`: schema, FK, numeric types, row-local checks, uniqueness and indexes, immutable data design. Migrations add composite FK/RLS/trigger SQL reviewed with rollback; no workflow side effects in model save hooks.
- `domain/`: pure Decimal policy and state validations, no HTTP/network. Keep policy versioned and tested.
- `services/`: explicit authorized command handlers with transaction boundaries or nested calls in posting coordinator, lock order, update projections and append ledger. No partial commit in internal domain services.
- `selectors/`: scoped queries, pagination, select_related/prefetch, read DTO projections; never global data leak.
- `contracts.py`: explicit command and result types for cross-domain calls; actor/tenant context not accepted from client blindly.
- `api/`: request validation and mapping, authenticate/authorize, invoke service or selector, translate typed exceptions to documented response; never persist client-supplied totals or elevated permissions.
- `admin.py`: limited support/inspection; never bypass tenant authorization or mutate immutable ledger. Admin access controlled separately.
- `tests/`: service and API positive/negative; cross-module real PostgreSQL concurrency tests in top-level tests.

### Example finance and posting decomposition (as needed)

```text
backend/apps/finance/
  models/{account,period,journal,invoice,bill,payment,open_item,allocation}.py
  domain/{accounting_rules,decimal_policy,period_rules}.py
  services/{post_journal,reverse_journal,allocate_payment,close_period}.py
  selectors/{journal,aging,trial_balance}.py
  contracts.py
  api/{serializers,permissions,views,urls}.py
  migrations/
  tests/

backend/apps/posting/
  models/{idempotency,posting_record,source_link}.py
  services/{quick_purchase,quick_sale,confirm_order,dispatch,invoice,
            receive_goods,post_bill,post_payment,reverse}.py
  domain/{lock_order,posting_policy}.py
  contracts.py
  migrations/
  tests/
```

Actual file count/splitting determined by approved use cases; avoid unused stubs. The posting app owns cross-module atomic document/ledger orchestration; finance owns journal line construction/account rules; inventory owns stock/costing rules. Do not let posting app turn into a generic dumping ground.

## 6. Low-level security design

```mermaid
sequenceDiagram
  participant C as Client
  participant A as Auth middleware
  participant T as Tenant context
  participant S as Service/selector
  participant D as PostgreSQL restrictive role
  C->>A: Session/token + requested workspace
  A->>T: Verified principal
  T->>T: Active membership + scope grant
  T->>D: Begin scoped transaction; SET LOCAL context
  T->>S: Trusted context
  S->>S: Required permission + target scope
  S->>D: Tenant-filtered query / command
  D->>D: RLS + same-tenant FK
  D-->>S: Scoped result
  S-->>C: Authorized response
```

- Auth ADR: choose secure HttpOnly same-origin web session or approved token/BFF, CSRF, session rotation/revocation, strict cookie attributes and allowed origins. Native later short-lived access and rotated refresh in Keychain/Keystore after approval. Do not put long-lived tokens in localStorage. Don't implement multiple competing auth strategies.
- Tenant selection: user may be member of several organizations; route slug/headers are request hints only. Membership check server-side from authenticated user. Resolve context for each request, including worker. Transaction-local PG context after narrow membership bootstrap; RLS USING/WITH CHECK, runtime non-owner/no BYPASSRLS and FORCE RLS, composite FKs (organization_id,parent_id), fail closed absent context. Ensure context covers actual queries including serialization and streaming; avoid cross-request leakage; migrations separate role.
- Authorization: permission code + tenant + branch + warehouse + record state + approved feature/module. Owner org-wide grants only within tenant. Platform operator cannot see tenant data automatically. Audit active support grant; maker/checker approvals where policy. Test direct URL/API with another tenant ID, list/filter/export, jobs/files, and revoked membership.
- Request context shape (conceptual): authenticated user ID, membership ID, organization ID, verified permission/scopes, request/correlation ID. Never set grants from submitted request.
- No secrets/credentials/customer personal data in logs; audit actor/action/scope/record/reason/time with redacted changes; append only. Native and web permissions enforced at service/API. Signed file permission checked again at download. Malware scanning and retention policy.

## 7. Low-level transaction system

```mermaid
sequenceDiagram
  participant U as Web client
  participant V as DRF command endpoint
  participant P as Posting coordinator
  participant DB as PostgreSQL
  participant W as Durable worker
  U->>V: Confirm / post + key + expected_version
  V->>P: Authorized normalized command
  P->>DB: BEGIN + scoped idempotency claim
  P->>DB: Lock source, credit/period, stock in approved order
  P->>DB: Check current state and totals
  P->>DB: Atomic documents + movements + journals
  P->>DB: Audit + committed outbox + key result
  P->>DB: COMMIT
  V-->>U: Verified response / conflict
  W->>DB: Claim committed job using lease
  W->>W: Adapter work, retry idempotently
  W->>DB: Record outcome and next state
```

**Invariant:** stock, GL, source status, idempotency and outbox cannot partially commit on an internal posting. External tax systems are not part of the DB transaction; reconcile unknown results explicitly.

### Command handler algorithm (pseudocode, not runnable Python)
```text
validate request and principal
resolve authorized tenant context
within one PostgreSQL atomic transaction:
    claim or check scoped idempotency key + normalized payload hash
    if existing result:
        re-authorize visibility and replay
    lock all affected rows in documented globally consistent order
    validate version, document state, scope, stock, credit, open period
    calculate quantities, costs, tax and monetary values server-side
    save typed documents and immutable stock/journal lines
    verify accounting balance and supported business invariants
    update stock/open-item projections
    append audit, outbox and idempotency result
commit
return result
```

Ensure credit lock and all relevant stock rows locked deterministically; finalize exact global lock hierarchy in M0, including period closing and new balance row creation safely. Avoid unbounded locks/transactions. For conflicts return documented 409, never silently override; bounded retries with same key where safe. Immutable ledger triggers/permissions and deferred balanced-entry enforcement complemented by service checks. Reversals append new entries, linked original, within approved period; no edits/deletes. Never rely on Redis/cache for current credit or stock.

### Representative domain flow data contracts
| Command | Input from client | Server-owned output/invariants |
|---|---|---|
| Order confirm | sales order ID, expected_version, Idempotency-Key | active customer, pricing snapshot, credit and availability, confirmed order + reservation; no revenue posting |
| Receive stock | PO and line IDs, qty/UOM/warehouse, supplier ref, version/key | accepted quantities, correct base units, stock receipt and approved valuation/GRNI; no over-receipt |
| Dispatch | order/reservation lines, approved qty/warehouse, version/key | consume reservation, issue stock, approved related posting; no oversell; tax gate if applicable |
| Post invoice | eligible delivery/line or approved service source, version/key | invoice and legal number as reviewed, server tax/total, AR/revenue posting, no duplicate billed qty |
| Payment | party/direction, amount/cash-bank method, approved open-item links, key | immutable payment/posting, valid allocation, party/currency/remaining; no negative outstanding |
| Return / reversal | original typed source lines, qty/reason/disposition, key | eligible return, original-cost policy, linked credit/reversal; original immutable |

## 8. Database layer implementation

Reference the companion 131-table proposed design. Start with approved subset, preserve UUID PK and tenant-local document identifiers, composite FKs. Inventory model owner is SKU variant even for simple product; UOM conversions and cost snapshots preserve history. Payment allocation references typed open item, not generic party/object ID. Do not use signals to generate accounting or stock records implicitly. All migration SQL reviewed for RLS, FK, check/unique, foreign key indexes, period/range/immutability, safe upgrade/backout.

```mermaid
erDiagram
  ORGANIZATIONS ||--o{ MEMBERSHIPS : grants
  ORGANIZATIONS ||--o{ BRANCHES : has
  BRANCHES ||--o{ WAREHOUSES : contains
  PRODUCTS ||--o{ PRODUCT_VARIANTS : sku
  PRODUCT_VARIANTS ||--o{ STOCK_BALANCES : projects
  WAREHOUSES ||--o{ STOCK_BALANCES : holds
  SALES_ORDERS ||--|{ SALES_ORDER_ITEMS : lines
  SALES_ORDER_ITEMS ||--o{ STOCK_RESERVATIONS : reserves
  SALES_ORDERS ||--o{ DELIVERIES : fulfills
  DELIVERIES ||--|{ DELIVERY_ITEMS : lines
  INVOICES ||--|{ INVOICE_ITEMS : bills
  DELIVERY_ITEMS ||--o{ INVOICE_ITEMS : source
  PURCHASE_ORDERS ||--|{ PURCHASE_ORDER_ITEMS : lines
  PURCHASE_ORDERS ||--o{ GOODS_RECEIPTS : receives
  GOODS_RECEIPTS ||--|{ GOODS_RECEIPT_ITEMS : lines
  SUPPLIER_BILLS ||--|{ SUPPLIER_BILL_ITEMS : bills
  POSTING_RECORDS ||--o{ STOCK_MOVEMENTS : posts
  POSTING_RECORDS ||--o{ JOURNAL_ENTRIES : posts
  JOURNAL_ENTRIES ||--|{ JOURNAL_ENTRY_LINES : lines
  ACCOUNTS ||--o{ JOURNAL_ENTRY_LINES : references
  INVOICES ||--o| OPEN_ITEMS : receivable
  PAYMENTS ||--o{ PAYMENT_ALLOCATIONS : settles
  OPEN_ITEMS ||--o{ PAYMENT_ALLOCATIONS : links
  SUPPLIER_BILLS ||--o| OPEN_ITEMS : payable
```

Reconcile: stock movement quantities/value = projection; active reservation remaining = reserved; GL debits = credits; open items reconciled to AR/AP control and credits per approved policy; GRNI/delivered-not-invoiced reconciled. Report results and resolve discrepancies, never auto-edit a ledger to conceal variance. Candidate indexes in schema design; use EXPLAIN on representative PG data. Use append-only historical ledgers and separate rollback/reversal, not generic soft-delete.

## 9. API boundary and contract handoff

Versioned `/api/v1/`. Routes below illustrative, subject to implemented names and approved requirements. Use resource list/detail/create/allowed draft updates plus explicit commands for state transitions. No generic arbitrary status update or delete posted records.

| App | Example endpoints |
|---|---|
| identity/tenancy | /auth/login, /auth/me, /auth/logout, /organizations, /organizations/{id}/select-context |
| access/config | /memberships, /roles, /templates, /configurations/preview, /configurations/{id}/activate |
| masters | /customers, /suppliers, /products, /units, /warehouses, /price-lists |
| inventory | /inventory/balances, /inventory/movements, /inventory/transfers, /inventory/counts |
| sales | /quotations, /sales-orders, /sales-orders/{id}/confirm, /deliveries/{id}/dispatch |
| procurement | /purchase-orders, /purchase-orders/{id}/approve, /goods-receipts/{id}/post, /purchase-returns |
| finance | /invoices, /supplier-bills, /payments, /accounts, /journals, /fiscal-periods, typed post/reverse/allocate actions |
| reports/ops | /reports/stock, /reports/trial-balance, /reports/ar-aging, /imports, /jobs/{id} |
| later/conditional | approved tax sandbox submit/reconcile, future native/AI/POS routes only under own gates |

Contract conventions: JSON UTF-8, UUID IDs, decimal strings for monetary/quantity amounts, ISO business dates/timestamps, pagination, whitelisted filters/order fields; envelope with error_code/message/field_errors/request_id (exact names establish verified implementation). 400 input, 401 missing auth, 403 denied (or 404 scoped object), 409 stale state/idempotency/stock conflict, 429 rate, 503 transient infrastructure. Do not expose SQL traces or secret data. Idempotency supported for sensitive commands as documented. Client sends only legitimate inputs; server computes totals, permission, stock, tax, account and document state.

Schema review sequence: endpoint implemented → permissions and actual tests → generate OpenAPI → inspect schema examples and documented errors → contract tests → publish schema version → type/client generation → frontend. Use actual schema/status examples; contract changes reviewed before rollout. No endpoint described here is claimed implemented.

## 10. Frontend system and per-feature structure

App Router pages compose feature components; routes read context, enforce appropriate session UX (security still backend). Shared UI has no domain business decisions. Next server-side methods may safely pass session cookies via approved auth strategy; filter credentials from logs. Public site SEO/indexable as approved, workspace protected noindex. Browser query keys contain org/membership/branch, filters; purge on logout/scope switch, abort previous requests, revalidate. Next route organization slug is validated by backend; never trust it alone. Client validation via Zod for UX, server remains authoritative.

Example:
```text
frontend/src/features/sales/
├── api/
│   ├── orders.ts
│   └── quotations.ts
├── queries/
│   ├── order-query-keys.ts
│   └── use-orders.ts
├── mutations/
│   ├── use-create-order.ts
│   └── use-confirm-order.ts
├── components/
│   ├── order-table.tsx
│   ├── order-form.tsx
│   ├── order-line-editor.tsx
│   ├── order-summary.tsx
│   └── order-confirm-dialog.tsx
├── schemas/
│   └── order-form-schema.ts
├── utils/
│   └── format-order.ts
└── tests/

frontend/src/app/(workspace)/workspace/[orgSlug]/sales/
├── quotations/
│   ├── page.tsx
│   └── [quotationId]/page.tsx
└── orders/
    ├── page.tsx
    ├── new/page.tsx
    └── [orderId]/page.tsx
```

Implement only after sales backend contract verified. Generated models/client in lib/api/generated; feature APIs use those types, avoid manual duplicate request contracts. Forms handle decimal strings, quantity validation, server price/tax preview; no client authoritative computation. Query invalidation after successful response, don't mark posted optimistically. Show status, source and approval reasons. Required states: loading, empty, no-access, error, stale version, processing, validation, success, timeout/retry. Draft vs posted actions visible; no edit/delete on posted records. Every irreversible finance action explicit confirmation and role check.

### Web screens by milestone
| M | Role(s) | UI |
|---|---|---|
| M1 | owner/admin/all staff | Login/workspace switch, onboarding, roles, templates, master data, responsive shell |
| M2 | warehouse/sales/accountant | Stock, quick receipt/sale, payment/open items, stock/TB/aging |
| M3 | sales/purchase/warehouse/approver | Quotation/orders, approvals, partial PO/GRN/delivery, transfer/count/returns |
| M4 | accountant/owner | Accounting reports, period close, approved tax status, print/export |
| M5 | owner/staff | Import wizard, dashboard, responsive field tasks, public demo |
| M6 | all | Accessibility, error recovery, pilot hardening |

UI design: restrained enterprise white/neutral surface and accessible accent, compact tables and document line editor, clear navigation by enabled modules and scope, business dates/currency formatting (INR), Inter/Noto Sans Kannada candidate font, WCAG 2.2 AA target, keyboard and touch support. No dashboards with fake figures; seed only isolated synthetic demo.

## 11. Native mobile app (future approval only)

V1 responsive web mobile workflows: stock/search, assigned tasks, quote/order draft, approval, online payment draft; no offline posting. If separately approved, use Expo/React Native with generated contract/types and shared design tokens, not Next DOM components. Secure storage; if offline drafts allowed, encrypted per-user/tenant, clear on switch/logout, reconnect revalidate price/stock/credit/period/tax/permissions with idempotent submit. Barcode camera fallback to manual SKU. No authoritative local ERP database. Native API security and app-store/device testing approved before release.

```text
mobile/                         # not created in V1
├── app/                        # Expo Router candidate
│   ├── (auth)/
│   └── (tabs)/
│       ├── home.tsx
│       ├── tasks.tsx
│       ├── stock.tsx
│       ├── activity.tsx
│       └── more.tsx
├── src/features/{sales,inventory,approvals,payments}/
├── src/components/
├── src/lib/{api,secure-storage,query}/
├── tests/
├── app.config.ts
└── package.json
```

## 12. Background jobs and external integration

Worker polls durable job records using leases/next-run and bounded retries; transactional outbox only emits after committed state. Claim eligible work via restricted dispatcher, then run in validated tenant-scoped transaction. Consumer dedup by tenant/consumer/event ID; external adapter request id/key or provider status lookup before retry, explicit UNKNOWN and registered-not-posted state; no exact-once claim. Redact payloads, minimal typed metadata, retry count and terminal dead queue, alert age/backlog. Integration adapters not in transaction-critical path. Only approved sandbox GST calls and no auto filing. Add Redis/Celery or Kafka later only after ADR and measured cost/throughput benefit.

## 13. Infrastructure and deployment

Dev Compose: postgres, backend, worker, frontend; optional reverse proxy, approved local storage adapter; worker uses same backend image. Test DB isolated, migrations separate role. Production proposed TLS ingress and separate app/worker processes/private PG/private object store, metrics/logging; staging separate credentials/environment. Scale stateless web and workers independently; scope cache, do not use replica for current stock/credit. Use SLO targets set from M0 measured workload (not guaranteed yet).

```mermaid
flowchart LR
  Internet --> TLS[Nginx / managed ingress]
  TLS --> Web[Next web]
  TLS --> API[Django API replicas]
  Web --> API
  API --> PG[(Private PostgreSQL)]
  Worker[Worker replicas] --> PG
  Worker --> Storage[Private object storage]
  API --> Storage
  PG --> Backup[Encrypted PITR / backups]
  API --> Monitor[Metrics and logs]
  Worker --> Monitor
```

Settings split base/local/test/production; env example variable names only: DB URL, migration DB role credentials separately, Django secret, trusted origins/hosts, allowed object store/bucket, app external URL, secure session settings, job lease/retry parameters, log level, approved sandbox credentials. Use secret manager/env, do not expose DB ports publicly. Record versions, health/readiness, alert latency/error/locks/queue/reconciliation/backup age. Backup restore into isolated environment and validate ledgers; rollback application only if schema compatible; destructive operation needs explicit approval.

## 14. Definition of done and repository review

- Start with M0 decisions and spikes, followed by M1 backend setup then neutral frontend.
- All code follows existing AGENTS.md header/clean-code instructions and authorized scope; avoid duplicate agent rules, unused blank packages and arbitrary architecture changes.
- Review dependencies/migrations/RLS and constraints, run PostgreSQL tests including negative cases and concurrency, verified OpenAPI, web integration.
- CI and milestone evidence recorded from actual runs, not copied sample command output. No claims of existing schema/endpoints or working UI from this design. Complete each milestone release gate before moving to next.

This repository plan is the proposed target layout; the user must approve integration with the actual repo. Exact dependency/version locks, auth strategy, tax/accounting policy, complete schema/SQL and provider integrations remain implementation decisions/tests, not finished software.
