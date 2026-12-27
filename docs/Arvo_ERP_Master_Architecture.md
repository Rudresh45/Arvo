# Arvo Business ERP — Master System Architecture and Development Requirements
**Design proposal v2.0 | 25 December 2026 | Distribution-first ERP SaaS**

Companion: `Arvo_ERP_Database_Design.md` (logical/physical design specification and relational data dictionary).

## 1. Design status and authority

This is an engineering design, not an audit of deployed software. No repository, live database, migration history, production accounting, tax registration or performance test has been inspected in this turn. The November 27 Master Blueprint recovers the long-term product vision and 79 proposed tables; the December 12 backend-first plan narrows the initial implementation. This proposal reconciles them, adds missing support tables, and makes suggested technical choices explicit. Approve changes to the master `plan.md` and ADRs before coding. The current AGENTS.md v3 is the single coding-agent instruction document; do not establish a competing instruction file.

### Source register
- [Arvo_Business_ERP_Master_Blueprint.docx](https://chatgpt.com/library?file_id=libfile_f61a6ce63b84819184333780a348aabe&account_id=personal) — broad reconstructed product architecture, proposed domains and 79-table list, not live implementation evidence.
- [CODEX.md](https://chatgpt.com/library?file_id=libfile_e57e187834c88191a5aace577853db4f&account_id=personal) — December 12 stack and scope reference; historical, superseded as an agent instruction file by AGENTS.md.
- [AGENTS.md](https://chatgpt.com/library?file_id=libfile_4f3a8c2763dc81918cf80215b04093af&account_id=personal) — v3 engineering contract, backend-first gates, constraints, safe coding practices.
- [07-implementation-plan.md](https://chatgpt.com/library?file_id=libfile_b6dc83ee7fe8819199c6fc7f115a9feb&account_id=personal) — M0 to M7 gates, accounting and tax decisions, dependency order.
- The companion schema includes the original 79 tables plus 52 proposed supporting tables (131 total, including conditional and later tables). Approve supporting tables and simplifications before migrating.

## 2. Product purpose and boundaries

Arvo is a multi-company/tenant ERP sold as SaaS. Each organization has its own modules, role assignments, branches, warehouses, currency/tax configuration, number sequences, and configuration version. A user can belong to multiple organizations but works inside one validated membership/context at a time. One organization is initially one legal accounting entity; multiple GST registrations/branches can be supported as explicitly validated tax profiles. A group with multiple legal entities uses separate organizations until intercompany/consolidation requirements are approved.

Initial customer: Indian building-materials distributors, wholesalers and similar SMBs. Example: a distributor buys cement/steel, receives stock, quotes a retailer, confirms an order, reserves stock, dispatches, invoices, collects payment and reconciles tax/stock/accounts. Arvo gives owners consolidated visibility within their authorized organization. The system is configurable, not business-specific forked software.

| Area | V1 distribution | Later |
|---|---|---|
| Identity and access | Organizations, branches, warehouses, membership, staff, RBAC, audit | Enterprise SSO, federation |
| Configuration | Two approved templates, versioned modules/fields/workflow profiles, guided onboarding | Arbitrary entity designer and workflow builder (never executable tenant code) |
| Masters | Products, units/conversions, categories, parties, locations, prices, accounts/tax mappings | Advanced variant and batch integrations |
| Inventory | Receive/issue/reserve, transfers, counts, adjustments, availability, moving average | Lot/serial, expiry/FEFO, large WMS |
| Procurement | Requisition (approved profiles), PO, GRN, bill matching, returns | Supplier portal, advanced sourcing |
| Sales | Quotes, orders, partial delivery and invoice, returns, credit notes | Ecommerce, CRM automation and omnichannel |
| Finance | GL, AP/AR, payments, allocation, credit limit, periods, reports, reconciliation | Bank feeds, consolidation, multi-currency revaluation |
| Tax | Approved Indian GST cases and sandbox IRN/EWB integration after M4 validation | Expanded tax regimes, live integrations after approval |
| Reporting/imports | CSV/XLSX mapping, controlled opening balances, reconciliation, exports, dashboards | Live Tally/SAP integration, advanced BI |
| User experience | Responsive operations web UI, mobile web for essential tasks | Native mobile proposal and POS retail | 
| AI | No runtime AI in V1 critical transactions | RAG, assistant with cited tenant documents, approved action requests |
| Manufacturing / HR / projects | Not V1 | BOM/MRP, work orders, payroll, attendance, project/costing, service industry and other modules |

No production tax rate, eligibility, legal numbering, posting rule, compatibility or external service approval should be inferred from this design.

## 3. Functional requirements

Identifiers are proposed for planning and acceptance traceability. Every requirement needs acceptance, failure and permission tests.

| ID | Requirement | Acceptance focus |
|---|---|---|
| IAM-01 | Owner creates organization; staff joins via verified invitation / scoped username | Membership and verified organization resolve server-side; inactive membership denied |
| IAM-02 | Role, permission, branch and warehouse grants | Least privilege; unauthorized direct API access denied, not just hidden UI |
| TEN-01 | Strict tenant isolation for queries, FK references, exports, jobs, files, caches | Other tenant IDs cannot expose or mutate data even with forged bodies/query parameters |
| CFG-01 | Install an approved industry template; preview, validate, approve and activate version | Two tenants use different menus/permissions without code forks; previous versions preserved |
| CFG-02 | Allowlisted typed custom fields on supported entities | Invalid type rejected; no dynamic Python/SQL; core finance fields cannot be overwritten |
| MDM-01 | Product/SKU/category/UOM and conversion, tax classification, warehouse | Duplicate tenant SKU and invalid UOM rejected; normalized base units for stock |
| MDM-02 | Customer/supplier addresses, contacts, credit terms, price lists | Correct authorized price, historical snapshot, due date |
| INV-01 | Stock balance by SKU/location; immutable movement ledger | Movement replay equals projected balance; quantity never negative under V1 policy |
| INV-02 | Reserve, release, issue, transfer, count and adjust | Concurrent reservations cannot oversell; linked movement and approval |
| PUR-01 | Requisition/PO approvals; partial receipts, over-receipt tolerance | Repeated receive command cannot duplicate stock |
| PUR-02 | Supplier bill, three-way match, GRNI and purchase return | Match receipt/PO quantities and values; post payable, variance and tax only once |
| SAL-01 | Quote → order → reserve → partial dispatch | Approved terms, stock, credit and version validated under locks |
| SAL-02 | Invoice, sales return, credit note | No duplicate invoiced quantities; original document references and reversals |
| FIN-01 | Balanced, immutable double-entry journals and chart of accounts | Debit=credit for each posted entry; close dates enforced |
| FIN-02 | Incoming/outgoing payments and allocations | Allocation <= open amount and available payment; duplicate retry harmless |
| FIN-03 | Trial balance, P&L, balance sheet, AR/AP aging | Golden fixture reconciles stock/COGS, GL, operational balances |
| TAX-01 | Effective-dated validated tax calculation, GST documents | Correct approved intra/interstate/other supported cases and snapshots; unsupported cases blocked |
| TAX-02 | IRN/EWB attempts only with approved provider and applicable rules | Unknown result triggers lookup/reconciliation, not blind resubmission |
| MIG-01 | CSV/XLSX staged imports and opening balances | Row errors, dry-run preview, authorization, committed result and recon report |
| OPS-01 | Audit, secure file upload/download, notification, durable job delivery | Audit redaction, permission checks, safe retry and failure visibility |
| WEB-01 | Accessible responsive user flows with real API contracts | Loading, empty, denied, failed, stale, success, print/export states |
| MOB-01 | Responsive field-sales and warehouse workflows | Scan/manual fallback, status synchronized, no unauthorized or offline posting (native later) |
| NFR-01 | Recovery, security, observability, performance | Demonstrated restore, permission tests, load and pilot evidence |

## 4. Backend framework decision

Django + DRF is the core. Django provides integrated ORM/migrations, authentication, password hashing, middleware, admin, permissions foundation and transaction API. DRF provides request/response serializers, viewsets, authentication classes, permission classes, pagination and throttling. Both Django and FastAPI can support sound accounting and concurrency; correctness comes from database transactions and domain rules, not framework speed. FastAPI is excellent for typed async APIs and streaming, but would require integrating SQLAlchemy/Alembic, auth/admin/permission conventions, and more lifecycle code. Defer any second backend until a measured independent service boundary is justified.

Proposed version baseline: Python 3.12 or 3.13 after dependency compatibility check; Django 5.2 LTS; compatible DRF and psycopg v3; supported PostgreSQL 16 or 17; Next.js stable supported release + compatible React, Node LTS, TypeScript. Pin exact tested dependencies in lockfiles and images. The old blueprint used Django 5 generally; choosing 5.2 LTS within that family is a stability recommendation, not an already-approved lockfile.

| Decision | Reason | Check before production |
|---|---|---|
| Modular monolith | Atomic stock + accounting, simple ops and deployment | Enforce module dependency contracts |
| Shared schema PostgreSQL | ACID, relational integrity, RLS, JSONB; low tenant setup overhead | RLS prototype, controlled schema migrations, backup/restore |
| DRF REST, /api/v1 | Web/mobile share verified API | OpenAPI generation and contract tests |
| Durable PostgreSQL jobs/outbox | No extra infrastructure needed at start | Worker lease/retry/idempotency and crash recovery |
| Redis/Celery optional | Cache and worker scaling if measured | Approved ADR; stock correctness never cache-based |
| React/Next.js | User already uses stack; flexible responsive UI | Auth, server-side session handling, correct query scope |
| Native app later, React Native + Expo candidate | Shared TS contracts and validation, native camera/scanner/push | Pilot needs, device testing, app-store budget, separate ADR |
| Object storage | Keep upload/media out of DB; signed scoped downloads | Scan/quarantine and retention |
| External gateway adapters | Avoid provider coupling | GST eligibility, sandbox, costs and CA approval |

## 5. High-level system design

```mermaid
flowchart TB
  web[Responsive Next.js web] --> edge[TLS reverse proxy]
  mobile[Mobile web / later native app] --> edge
  edge --> api[Django REST API]
  api --> auth[Identity / membership / scope]
  auth --> domains[Domain services: masters, sales, inventory, buying, finance]
  domains --> posting[Atomic posting / reservation]
  posting --> db[(PostgreSQL: tenant data + ledgers + outbox)]
  domains --> db
  api --> store[Private object storage]
  worker[Durable job worker] --> db
  worker --> adapters[Provider adapters: email / approved GST sandbox / PDF]
  worker --> store
  api --> obs[Logs, metrics, traces]
  worker --> obs
  db --> backup[Encrypted backup and recovery]
  worker -. approved phase .-> optional[Redis / broker / search / AI]
```

One deployable Django application plus separately running workers using the same code and database. Requests only enqueue work that is safe to defer. Authorization, credit/stock decision, business document state and accounting posting are synchronous transactions. Do not make finance eventually consistent. The worker is not a second independent microservice.

### Logical layers
1. Delivery: views/routes, serializers, error mapping, authentication, validated tenant context.
2. Application: use-case services, authorization, state transitions, transaction coordination, idempotency.
3. Domain: pricing, taxes, UOM, credit, costing, ERP document and accounting rules.
4. Persistence: Django models/migrations; selectors scoped to tenant and grants; repository/query boundaries where useful.
5. Integration: versioned outbox, adapters for storage, messaging, sandbox tax; no provider calls while holding long DB locks.
6. Operations: jobs, audit, metrics, health, backups, migrations, CI/CD.

### Suggested Django apps and ownership
| App | Owns | Public dependency |
|---|---|---|
| identity | User, session, credentials | None |
| tenancy | Organizations, membership, branch, settings | identity |
| access | RBAC, scoped grants | tenancy |
| configuration | Templates, modules, versions, custom field defs | access, tenancy |
| masters | Parties, products/SKU/UOM, price lists | tenancy, configuration |
| inventory | Warehouses, balances, reservations, movements | masters |
| sales | Quote, order, delivery, return | masters, inventory contracts |
| procurement | Requisition/PO/receipt/return | masters, inventory contracts |
| finance | Accounts, periods, journal, invoice/bill, payments, allocations | masters |
| taxation | Tax codes/rates/profiles, external registration tracking | taxation interfaces, master/config data |
| posting | Coordinates inventory, finance, sales/procurement use cases | public service interfaces only |
| workflow | Approved approval profiles, approvals | access and domain APIs |
| integrations | Imports, file mappings, outbox/inbox, external adapters | domain public services |
| reporting | Authorized read models and exports | selectors and ledgers |
| operations | Jobs, audit, security events, notifications | scoped context |
| platform | Subscription/entitlement/usage | tenancy, configuration |
| documents / ai | File metadata; later tenant RAG | access, scoped documents |

Resolve dependency cycles by separating domain commands/contracts and the posting orchestrator; sales/procurement should not directly call finance ORM internals. A transaction may coordinate modules because all are in the same database. Use architecture tests/import-linter. Cross-domain reads for reconciliation/reporting use explicitly approved selectors. Domain state changes through services, not Django signals or admin edits.

### Proposed repository
```text
arvo/
  AGENTS.md
  plan.md
  docs/
    requirements/             # requirement IDs and acceptance
    architecture/             # diagrams, ADRs, boundaries
    database/                 # schema spec, ERD, migration decisions
    api/                      # generated schema and handoff evidence
    ux/                       # screen inventory, design tokens, flows
    tests/                    # fixtures, QA and traceability
    release/                  # operational runbooks and gate evidence
  backend/
    manage.py
    config/settings/          # base, local, test, production
    apps/<domain>/
      models.py
      services/
      selectors/
      api/
      migrations/
      tests/
    tests/                    # cross-domain, RLS, end-to-end API
    pyproject.toml
    Dockerfile
  frontend/
    app/                      # Next App Router (public and authorized)
    features/
    components/
    lib/                      # API client, session, formatting
    types/generated/
    tests/
    package.json
    Dockerfile
  mobile/                     # do not initialize until approved
  infra/                      # Compose, reverse proxy, scripts
  .github/workflows/
  .env.example
```

## 6. Tenancy, authentication and security

- One global user, one or more memberships. Owner identity may log in using email; staff scoped username includes organization context as required. Authenticate before checking membership, then verify active tenant, grant, applicable module entitlement and record scope. Never trust `organization_id` in the body.
- Recommend cookie-based web session or same-origin backend-for-frontend with secure HttpOnly session/refresh cookie, CSRF and HTTPS; short-lived access tokens and rotating refresh for native app only if approved. Never put long-lived tokens in localStorage. Native tokens stored in platform secure storage. Revocation on password change, suspension and membership removal. Confirm auth ADR before M1.
- Permission keys use stable codes, e.g. `sales.order.confirm`, `inventory.stock.adjust`, `finance.journal.post`. Role assignments scoped either org-wide, branch or warehouse; an explicit grant determines visibility. Separation of duties: maker cannot approve own restricted transaction if policy requires it. Platform admin has separate control-plane permissions; not automatic permission to read tenant business data. Break-glass support time-bound, justified, logged and reviewed.
- DB defense in depth: every tenant-owned record organization_id NOT NULL; same-tenant composite FK plus RLS, scoped app role not table owner/no BYPASSRLS, SET LOCAL context within an explicit transaction, safe pooling, role-specific migration credentials. Empty context denies tenant access. Verify all request paths, admin, workers and exports. Branch/warehouse authorization enforced in services/selectors including detail and aggregate queries.
- Use strong password hashing (Django supported Argon2 option), MFA for privileged accounts as an approved security step, email verification, rate limits, lockout/backoff, rotation, strict CORS/CSRF. No secrets in source/logs. TLS, private networks, encryption at rest, backup encryption, dependency/secret scanning, upload MIME/size and malware scanning, quarantine, authorized expiring download links. Personal/tax data redacted in logs, audit append-only. Retention and access policy approved before pilot.
- Privacy and applicable Indian statutory obligations: define data inventory, legal retention, export/deletion request process, breach response and backup deletion lifecycle; seek specialist/legal review. Finance documents cannot be silently deleted because of a generic personal deletion request; lawful correction and retention policy applies.

## 7. Database strategy

The companion file defines table-level schema, columns/types, constraints, indexes, RLS, ERD, lifecycle and reconciliation. PostgreSQL is source of truth; caches/search are derived. Django migrations are authoritative executable schema; schema specs and ERDs are design artifacts. Avoid an EAV-only database, separate executable schema per customer, and raw dynamic user SQL.

Highlights:
- UUID identifiers, tenant-scoped business numbers, timestamps UTC, business dates per timezone/fiscal period, DECIMAL/NUMERIC amounts/quantities; no floating-point money.
- Products use a stock-keeping variant (even standard item has one default SKU) and base UOM; documents snapshot quantity, conversion, tax, pricing and account mapping.
- Stock movements and journal lines immutable after posting. Balances are projections maintained atomically. Reversals link to original movement/entry.
- Payments allocate to typed open items (invoice OR supplier bill; no unverified polymorphic ID). AR and AP balances reconciled to GL.
- Versioned configuration and tax rates; JSONB only for validated flexible metadata/extras.
- Transactional outbox and idempotency store; retry consumes event IDs once, not blindly repeating side effects.
- No generic soft-deletion of posted records. Use inactive master data, reverse/cancel according to state.
- Migration sequences: global identity → tenant → access/config → masters → inventory → finance → sales/purchase → postings/tax/workflow → imports/operations → deferred extensions. Cross-app FK cycles resolved in separate reviewed migrations.

## 8. Critical workflows and low-level design

### 8.1 Order to cash
```mermaid
flowchart LR
  Q[Quote] --> O[Confirmed order]
  O --> R[Reserve stock]
  R --> D[Partial or full dispatch]
  D --> I[Invoice]
  I --> P[Receive payment]
  P --> A[Allocate and reconcile]
  D --> C[Sales return / credit]
  I --> C
```
Confirm order: authenticate/authorize → idempotency lock → verify configuration/version, customer, price, credit, available stock → lock stock rows and customer credit control in deterministic order → save accepted price snapshots, order lines, reservations and outbox → commit. Confirmation is not revenue posting. Delivery: validate reservation and requested qty, lock order/reservations/balances, create stock ISSUE movement, release consumed reservation, post COGS/delivered-not-invoiced using approved policy, save delivery and event atomically. Invoice: validate quantity not already invoiced, approval, period, approved tax, number; post AR/revenue/tax and clear relevant interim accounts where applicable. Payment: record cleared/unapplied payment or allocate atomically to open items. Return: reference original delivery/invoice line, check unreturned quantity, authorize disposition, receive returned stock if resalable and reverse accounting/tax by approved credit-note policy.

### 8.2 Procure to pay
```mermaid
flowchart LR
  R[Requisition] --> P[Approved PO]
  P --> G[Partial GRN]
  G --> M[Three-way matching]
  M --> B[Supplier bill]
  B --> Y[Payment and allocation]
  G --> T[Purchase return / debit note]
```
Receipt stock and GRNI in one transaction. Match PO, GRN and supplier bill based on quantities, unit values, tax and tolerance policies; block unexplained over-receipt/over-bill. Supplier bill clears GRNI, posts payable/tax and approved purchase price variance; account for freight/landed cost according to decided policy. Supplier payment debits payable/credits cash-bank; verify allocated amount, currency and counterparty. Return from stock references receipt, cost basis and supplier credit/debit note; reconcile unbilled receipts and open balances.

### 8.3 Inventory and finance invariants
- Available = on_hand - reserved, derived; available >= 0 in supported V1 policy; base quantity/reversal signs validated. Stock transfer creates issue and receive with explicit in-transit state if not immediate.
- Moving-average cost: for an approved inbound purchase, (old value + incoming recognized cost)/(old qty + inbound qty). Determine rounding, zero-stock, returns, landed cost, late bills, backdating and negative stock policy in M0. Store cost/value snapshot on movement, never recompute historical COGS silently.
- Journal must balance by currency/book, only positive debit or credit on a line (not both), at least two valid lines, open fiscal period; posting in one transaction verified via service + deferred SQL constraint trigger as appropriate. Account mapping and tax snapshots retained.
- Invoice posting illustrative only: Dr AR gross, Cr sales net, Cr tax liability; issue stock: Dr COGS (or approved interim account), Cr inventory; receipt: Dr inventory, Cr GRNI; supplier bill: Dr GRNI + eligible input tax and approved variance, Cr AP; payment: Dr bank/cash, Cr AR or Dr AP, Cr bank/cash. Exact entries require CA-approved mapping and policy before implementation.
- Derived statuses (partially received, shipped, invoiced, paid) are calculated from line-level links and quantities; if persisted, synchronized under locks. Optimistic version checks on edit; stale version returns conflict.
- Invoice and external registration cannot be cancelled by removing DB rows; linked correction/credit/reversal; closed-period changes require authorized current-period correction.

### 8.4 Idempotency and concurrency sequence
```mermaid
sequenceDiagram
  participant U as Web/Mobile
  participant A as DRF API
  participant S as Posting service
  participant D as PostgreSQL
  participant W as Job worker
  U->>A: command + Idempotency-Key + version
  A->>A: authenticate and authorize scoped context
  A->>S: validated command
  S->>D: begin; claim idempotency key
  S->>D: lock affected rows in stable order
  S->>D: validate, save documents/ledger/outbox
  S->>D: persist outcome and commit
  A-->>U: verified result
  W->>D: claim committed outbox/job
  W->>W: idempotent processing / adapter
  W->>D: record outcome or retry state
```
Hash request payload for duplicate-key conflict; key scope is organization + operation + authorized actor/client; replay returns prior successful outcome only after authorization. Retry transient DB serialization/deadlock errors with bounded backoff and same key. Claim worker jobs with leases, SKIP LOCKED, bounded retries, terminal queue, monitoring, deduplicate consumers. At-least-once delivery; no promise of exactly-once third-party calls. Outbox/versioned events include event_id, type, schema_version, tenant_id, aggregate_type/id, occurred_at, correlation_id and minimal non-sensitive payload. Cache invalidation only after commit. Never use cache to decide current available stock or credit.

### 8.5 External registration
Use state machine draft → ready → submitted → registered/rejected/unknown → cancelled if provider supports it. Reserve legal number according to approved rules. Store request hash, provider correlation/reference, sanitized outcome, attempts and external IDs. Do not keep DB row locks during network calls. On timeout mark UNKNOWN, query provider before retry; reconcile registered-but-not-posted state before dispatch/release if required. Gate actual e-invoice/EWB only for eligible businesses, supported document kinds and reviewed sandbox/provider workflow. No fabricated IRN/EWB. Do not auto-file tax returns.

## 9. API design (proposed, NOT verified)

Design then implement/test against actual OpenAPI. Resource CRUD is limited by domain state; commands explicitly transition state. Use JSON, ISO dates, UUIDs, decimal strings, tenant context selected by authenticated membership, pagination for collections, consistent error envelope `code/message/field_errors/request_id`. Return 400 validation, 401 unauthenticated, 403 denied, 404 for inaccessible objects as appropriate, 409 stale version/conflict/idempotency misuse, 429 rate limited. No mass assignment of tenant, totals, role, account, cost, posted status. Response schema sensitive fields permission-gated.

| Domain | Representative /api/v1 routes |
|---|---|
| Auth | POST /auth/login, /auth/logout, /auth/refresh if token ADR; GET /auth/me |
| Tenant | GET /organizations, POST /organizations, POST /organizations/{id}/select-context; membership, invitation, role and grant routes |
| Configuration | GET /templates, POST /configurations/preview, POST /configurations/{id}/activate, GET /modules |
| Masters | /products, /units, /customers, /suppliers, /warehouses, /price-lists |
| Stock | GET /inventory/balances, /inventory/movements; POST /inventory/transfers, /inventory/counts, /inventory/adjustments |
| Sales | /quotations, /sales-orders; POST /sales-orders/{id}/confirm, /cancel, /deliveries/{id}/dispatch |
| Purchasing | /purchase-orders, /goods-receipts; POST /purchase-orders/{id}/approve, /goods-receipts/{id}/post, /purchase-returns/{id}/post |
| Finance | /invoices, /supplier-bills, /payments, /credit-notes, /accounts, /journals, /periods; command routes /{id}/post, /reverse, /allocate |
| Tax | /tax-codes, /tax-registrations, /tax-documents/{id}/submit, /reconcile, /cancel (approved phases only) |
| Reports | /reports/stock, /reports/trial-balance, /reports/profit-loss, /reports/balance-sheet, /reports/ar-aging, /reports/ap-aging |
| Imports/ops | /imports, /imports/{id}/validate, /commit; /jobs/{id}, /documents, /notifications, /audit |
| Future | /ai/conversations, /ai/action-requests, /pos/checkout (approved separate phase) |

Command request example for confirm: `{"expected_version":3}` plus `Idempotency-Key` header; totals calculated by server, user may submit only allowed business inputs. In example response IDs are placeholders, amounts strings, state version incremented. Generate TypeScript clients/types from reviewed live schema; never treat illustrative routes as implemented.

## 10. Web application architecture and interaction design

Next.js App Router with public pages (marketing/demo) separate from authenticated ERP. Client uses TanStack Query for scoped server state + React Hook Form/Zod validation, not duplicated accounting logic. Server enforces all validation; persist only UI preferences, not secrets or global tenant data. Query keys include membership/organization/branch and all relevant filters; clear caches on logout/scope switch, abort stale requests; preserve no sensitive cross-tenant offline cache. Server-render public SEO pages; noindex authenticated routes, never publish business data in metadata. Use exact role/menu from current configuration; route guards and server checks. Accessibility target WCAG 2.2 AA; keyboard navigation, focus, accessible labels and errors, high contrast, non-color-only statuses, responsive tables.

Design proposal (not final branding): white/neutral surfaces, charcoal text, restrained accent, clear data density, 6–8px corners, simple Lucide icons, Inter/Noto Sans Kannada fallback, avoid unnecessary gradients and animation. Support English initially; Kannada localization and translated business/legal documents as approved. Format INR using Indian grouping, locale date (business records retain ISO and explicit timezone). Keep user timezone separate from accounting calendar.

### Web information architecture
| Role | Home | Core screens |
|---|---|---|
| Platform admin | Tenant/platform operational health | Organizations, plans/entitlements, template registry, safe support audit |
| Owner/organization admin | Business KPIs and exceptions | Setup, branches, staff, roles, config versions, all permitted business areas |
| Sales manager/executive | Open quotes/orders, collections | Parties, product catalog, quotation, order, price/discount requests, delivery status |
| Purchase manager/buyer | Pending requisitions, supplier POs | Supplier, requisition, PO, receipt progress, bill match and supplier return |
| Storekeeper | Stock and pending receiving/picking | Stock lookup, receipts, reservations, dispatch, transfer, counts, variance |
| Accountant | AR/AP aging, pending posting, tax exceptions | Invoice, supplier bill, payments, journals, period close, reports and exports |
| Approver | Pending work with decision context | Approval inbox, record detail, accept/reject with reason |
| Auditor/viewer | Read-only approved reports | Ledger drill-down, audit trail, reconciliation and exports when permitted |

### Screen-level UX and fields
| Screen | Key controls, displayed data, actions | Essential states |
|---|---|---|
| Sign-in/workspace | Email or org+staff username, password, MFA if enabled, organization selection | Invalid/locked/invited/scope expired |
| Guided onboarding | Template, business/legal identity, currency/timezone, contacts, branch/warehouse, tax status, review | Draft, invalid mapping, preview, activation pending |
| Dashboard | Real authorized revenue, available stock, overdue AR/AP, orders and exceptions with date/scope filters | Loading/no activity/permission/error |
| Customers/suppliers | Search, status, code/name/contact, addresses, GST field, terms/credit, balance | Duplicate, inactive, denied, import issues |
| Products | Category, default SKU, base/sales UOM, conversion, price/tax mapping, reorder, active | Invalid UOM, duplicate SKU, price history |
| Inventory | Warehouse/SKU, on hand/reserved/available, valuation permissions, movement drilldown | No stock, filtered scope, stale, issue conflict |
| Quote/order editor | Customer, date/expiry, price list, items, qty/UOM, discount, freight, tax preview, totals read-only | Draft, stale price, credit/stock denied, approval |
| PO/GRN | Supplier, order rows, received qty, warehouse, condition, match exceptions | Partial, duplicate receipt, tolerance rejection |
| Dispatch | Order/warehouse, pick/reservation lines, quantity, address, transport info and tax-gating flag | Partial, insufficient reserved, provider unknown |
| Billing | Delivery/receipt link, issue/due dates, tax summary, totals, account posting status, print | Draft, posted, partial settlement, credit/reversal |
| Payment | Customer/supplier, direction, amount/date/channel/ref, open items and allocations | Overpayment policy, idempotent retry, pending approval |
| Accounts | Chart tree, account types, posting period, journal lines, debit/credit totals | Closed period, imbalance, denied posting |
| Reports | Dates, branch/warehouse/party, filters, totals and detail drilldown, export | No data, paginated, export pending/failed |
| Config/security | Role and scope grants, module selection, version compare/activate, audit | Conflict, deny, safe rollback as new version |
| Imports | Upload mapping, sample, staging validation, preview, errors CSV, commit/recon | Progress, invalid rows, duplicate, atomic/partial policy documented |

Desktop: white sidebar for enabled modules, top scope selector/search/user menu, main list/detail/workspace, tables with column priority, consistent status and action bar. Business document creation uses full-page forms, line editor with keyboard support, summary and sticky contextual actions. Destructive/financial action confirmation explains consequences, amount, document state, required permission/reason; do not allow edit/delete on posted states.

## 11. Mobile UI and architecture

V1: responsive web/PWA-like experience is the mandatory deliverable (no offline write promise). Recommend a separate React Native + Expo Android/iOS app only after pilot demonstrates field needs and an approved ADR. A native app consumes the same DRF contracts, no separate database or duplicated finance engine; share generated API types, validation schemas and design tokens, not Next.js DOM components. Support phones and tablets, camera-based barcode scanning when supported, manual SKU entry fallback, readable touch targets (44–48px), safe area, screen-reader labels and simple navigation.

### Mobile navigation
Bottom tabs for Home, Tasks, Stock, Activity, More (adapt to user role); relevant action button e.g. New order or Scan. More includes switch organization/branch, profile, settings and sign-out. Hide unavailable screens but do not replace server authorization.

| Persona | Mobile-first flows | Required screens and constraints |
|---|---|---|
| Owner | Check sales/stock/overdue, view exceptions, approve | KPI cards, filtered detail, approval with reason and record version |
| Field sales | Find customer, lookup products, quote, order draft | Customer selector, scan/search SKU, qty/UOM, totals preview, submit online, status |
| Warehouse | Receive/scan, pick, issue, transfer, count | Assigned tasks, scan/manual fallback, item/warehouse confirmation, exception and sync status |
| Delivery | Open assigned deliveries, status, proof if authorized | Delivery list/detail, contact/address minimized, optional proof upload; no bypass of dispatch/tax gate |
| Finance | Payment collection draft, open items, receipt view | Payment draft/submit, allocation preview, result/receipt; no offline journal post |
| Approver | Review and approve/reject | Amount, source links, risk exceptions, separation of duties, confirmation |

Proposed phone layout: scope + status at top, cards/lists instead of wide tables, sticky bottom action, one form section per step; order lines as editable cards, amount shown as server preview, offline/processing/conflict banners. Small-screen management/config and complex reports remain web-first.

Mobile security/data: Keychain/Keystore via secure storage for native refresh token; biometric unlock optional local convenience, not identity proof; no secrets in app bundle. Do not cache sensitive tenant data by default; wipe scoped cache on sign-out/tenant switch, short TTL if approved. Offline reading/drafts only under explicit policy (encrypted per-user/tenant; distinguish draft from posted). On reconnect revalidate membership, latest prices, inventory, credit, period and tax, submit with idempotency key and version. Server may reject conflict; never silently override or claim success. Push notifications carry non-sensitive IDs, re-fetch authorized detail. Verify device permissions, app signing, store privacy disclosures, supported OS/device matrix and accessibility before native release.

## 12. Non-functional requirements and scalability

These are proposed M0/pilot targets, not measured results. Size workloads from interviews; benchmark with recorded dataset and hardware. Example initial test profile: 3 pilot tenants, 20 concurrent sessions total, 10k SKUs/tenant and 100k movement rows/tenant, including simultaneous postings. Proposed p95 simple list/read <= 500 ms at service boundary; common local transactional commands <= 2 s excluding external provider; long reports/imports asynchronously with progress. Set thresholds by measured pilot. Do not claim unlimited scale.

- Availability proposed pilot 99.5% monthly; backups target RPO <= 15 min and RTO <= 4 h only when PITR and restore are tested. Define maintenance windows, incident ownership, escalation, retention and budget.
- Tune indexes with EXPLAIN ANALYZE using tenant-filtered workloads, eliminate N+1 (select_related/prefetch), cursor pagination for ledgers, filtered projections, async exports and keyset retrieval. Connection pool with tested SET LOCAL handling. Scale web and workers independently; add dedicated read replica only where stale reads acceptable (not posting), then partition/archive high-volume append-only tables with migration/retention plan.
- Cache safe aggregate/lookup results only after tenant scoping and permission checks. PostgreSQL text search/trigram if measured; OpenSearch only derived and tenant-scoped with secure reindex. Kafka optional transactional outbox publisher and consumer inbox if throughput/integration warrants. AI never authoritative for money/stock.
- Metrics: API latency/error rate, DB connections/locks/deadlocks, job backlog/retries/age, outbox lag, failed external tax status, stock/GL variance, backup freshness. Correlation IDs and structured redacted logs; alert on threshold. Track business reconciliation anomalies without exposing private payloads.

## 13. Infrastructure and delivery

Development: Docker Compose services PostgreSQL, backend, worker and frontend, optional local object-store emulator only if approved; dependencies and migrations pinned; optional profiles Redis/Celery. Production proposal: TLS ingress, same-origin web/API reverse proxy, Django app replicas, dedicated workers, managed PostgreSQL or maintained instance (private network), private object storage, monitoring/backup, separate staging and production. Never put production database on a public port. Use least-privilege secrets per service and sterile test fixtures.

Required environment configuration: DATABASE_URL and migration role separately, Django SECRET_KEY, allowed hosts, trusted origins, frontend API base, secure cookie settings, email sender/test adapter, object store endpoint/bucket/credentials, worker lease/retry config, log level, optional provider sandbox credentials. Store real secrets in secret manager/environment, never in examples. Keep local/test/staging/prod config separate; no production demo data.

CI: resolve locks, lint/static types, Django system checks, migrations dry-run + apply fresh and upgrade on PostgreSQL, tests incl RLS with restricted role, concurrency, ledger fixture/reversal, schema diff, contract and client generation, Next lint/typecheck/test/build, Playwright E2E, security/dependency/secret scans, artifact and migration review. Deploy staging with additive migrations first, verify health/read/write smoke, recon and rollback. Backups/PITR restore to isolated environment tested and documented; destructive migrations or external financial calls only with explicit authorization. Revert application independently only if schema compatible; account for irreversible data changes.

## 14. Development pipeline (mandatory per milestone)

```mermaid
flowchart TD
  A[Requirements and acceptance] --> B[Domain and database design]
  B --> C[Backend implementation and reviewed migrations]
  C --> D[Backend tests on real PostgreSQL]
  D --> E{Verified API and backend gate?}
  E -- No --> C
  E -- Yes --> F[Frontend with real API]
  F --> G[Integration and E2E tests]
  G --> H{Release gate}
  H -- Fail --> B
  H -- Pass --> I[Next approved milestone]
```

Do not first implement all backend modules and postpone frontend indefinitely. After neutral scaffold in M1, complete each milestone backend then its frontend and integration acceptance. Never implement functional frontend against fabricated contracts. If gate fails, leave corresponding UI pending.

| Milestone | Scope | Gate evidence |
|---|---|---|
| M0 — discovery & spikes | Interviews; supported flows; tax/CA policy; tenancy RLS prototype; posting/idempotency/concurrency prototype; version/hosting decisions | Approved ADRs, sample docs, policy decisions, golden fixture, actual prototype tests and blockers |
| M1 — foundation | Backend initialization first; migrations, CI, auth, tenants/scopes, audit, template wizard, masters/import staging; neutral frontend then verified real flows | Two distinct tenants/templates, negative access results, schema and API evidence, no hardcoded tenant IDs |
| M2 — transactional core | Stock ledger, reserves, moving average; account/period/journal/posting, quick purchase/sale/payment, basic reports | PG concurrency, ledger/stock/aging reconciliation, idempotency and E2E golden fixture |
| M3 — distribution | Quotes/orders, partial delivery, credit; PO/requisition/GRN/matching, returns/transfers/counts, discounts/freight | No over-issue/overreceipt/duplicate posting; full flow recon and permission cases |
| M4 — GST & finance | Approved accounting reports/periods; effective tax rules, invoice print, mock then approved sandbox adapter, recon/unknown cases | CA and provider eligibility/sandbox evidence, unsupported cases blocked |
| M5 — onboarding/reporting | Excel/CSV mappings, openings/recon, authorized dashboards/exports, responsive tasks, isolated demo | Representative user task completion, import/print roundtrip, demo isolation |
| M6 — release hardening | Security/load, backup restore, runbooks, accessibility, up to 3 supervised pilot businesses | Recovery and approved pilot signoff; zero critical defects/unexplained variance; rollback |
| M7 — retail (re-estimate) | POS, shift close, retail returns, approved tax, tested printers | Reuse ledger services, retail-specific validated workflows; native app/future modules separately approved |

Historical plan estimates ~40 weeks for a 2–3-engineer team through hardening; not a commitment. A solo engineer should plan longer and reduce scope rather than skip gates. Use feature acceptance evidence: req ID, commit/PR, reviewed migration, command/results, generated schema diff, screenshots, test report, risk, rollback. AGENTS.md calls for file header comment only in human-maintained source (not JSON/generated/mandatory directives), no dead or commented code, no secret/destructive changes. Retain required framework registration/migration files.

### High-value test matrix
| Test | Expected |
|---|---|
| Cross-tenant list/detail/create/write/export/cache/background job and composite FK | Denied/no leak/DB rejects foreign tenant references |
| Branch/warehouse and role deny even when guessed IDs | Denied or no scoped record |
| Two orders compete for last stock | Only supported total reserves; no negative available |
| Receive/distribute same command twice or after timeout | Same authorized outcome, no additional movements/journals |
| Partial dispatch, partial invoice, multiple receipts/bills/returns | No over-quantity, proper links and remaining qty |
| Journal imbalance, closed period, invalid account | Rejected, transaction rolled back |
| Payment allocated beyond invoice/available amount; wrong party or currency | Rejected |
| Reversal and ledger replay | Stock value and GL reconcile; original immutable |
| External timeout/registered-not-posted/provider rejection | Explicit state + recon; no duplicate legal submission |
| Import bad row, duplicate, opening mismatch | Preview/error and safe commit policy, audited results |
| Worker crash after external send and before ack | Idempotent lookup/recovery as supported, no false success |
| Frontend expired session, empty list, 409, mobile reconnect | Correct UX; re-auth/retry/revalidate, no fake posting |
| Backup restore and migration upgrade | Demonstrated recovery and data consistency |

## 15. Requirements to begin building (M0 checklist)

Business inputs: 2 real distributor workflow interviews; anonymized customer/supplier/product masters; sample quotation, PO, GRN, invoice, payment, return, stock report, chart of accounts, tax registration details and sample Tally export; sample edge cases/approval matrix/roles; supported sales/purchase documents and tax scenarios; expected volumes/locations; pilot success metrics. Do not ingest actual private records into public fixture/demo. Confirm whether single GSTIN or multiple tax registrations, number series, fiscal year, credit limit policy, warehouse model.

Accounting decisions with qualified CA: approved chart/account mappings, moving-average with valuation policy, return cost basis and damaged stock, GRNI/PPV and landed cost, delivered-not-invoiced/revenue timing, cash/unapplied receipts, tax rounding/RCM/ITC, journal reversal and closed periods/opening balances. Establish golden example reconciled with expected stock/AR/AP/tax/TB. Legal/provider eligibility and sandbox credentials/budgets before M4.

Development requirements: Git/GitHub, Python venv/uv (choose/pin one), Node LTS/npm, Docker Desktop/Compose or Docker Engine, PostgreSQL, IDE, Postman/HTTP client, pytest, sample fixtures, local/staging hosting and object store. Suggested local machine: 4+ CPU cores, 16 GB RAM recommended, 30+ GB free disk; optional stacks not required for MVP. Production sizing based on workload tests. Engineering roles: backend/domain engineer, frontend engineer; QA/security/DevOps and business/CA reviewer shared or external. Native devices/test store accounts only if mobile phase authorized.

First concrete tasks: approve M0 product scope and decision register; design and test scoped PostgreSQL RLS with real restricted DB role; approve accounting golden fixture; model identity/tenancy/RBAC; only after M0 gate create backend scaffold; then neutral web scaffold, foundation migrations, tests and verified APIs; implement functional screens based on M1 handoff.

## 16. Future expansion without overengineering

Industry packs map allowed modules, role presets, numbering, field definitions, tax/price/mapping presets and approval profiles to existing domain primitives. Activate version atomically after validation; audit diff; reverting configuration creates a new version, not rewriting historical transactions. Manufacturing/HR/CRM funnels/POS must be designed as additional domains, with their own schema and gates; do not pretend the current table catalogue fully implements them.

Future AI: tenant-isolated document upload/chunks/vector index, role- and document-scoped retrieval, cited suggestions, prompt-injection defenses, action requests require explicit approval + ordinary domain service authorization/validation. No raw user/AI SQL, dynamic code or AI-written irreversible journal. No tenant data sent to a provider without approved privacy policy, contract, controls and budget. Dedicated FastAPI service, pgvector, Redis/Kafka/OpenSearch can be evaluated when measured workload or independent deployability requires them.

## 17. Decisions pending approval

ADR list: tenant legal entity and branch/GST scope; framework/version locks; auth/web/native session model; tenant RLS/connection pool; accounting and costing; credit and overpayment policy; document numbers and tax eligibility; supported templates/custom fields; object storage; jobs/retries; expected workload, SLO/backup; native app scope; optional infrastructure/AI. The expanded schema and screen map are proposals, not implemented or approved. The first coding instruction remains M0, not building every listed table or full mobile app at once.
