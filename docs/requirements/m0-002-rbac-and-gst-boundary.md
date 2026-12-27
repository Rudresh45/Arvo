# M0-002 — Tenancy, RBAC/Maker-Checker Matrix, and GST Boundary

**Status:** `PARTIAL` (DRAFT matrix — `ADR-0003` baseline authored; owner/security signoff pending on permissions, maker-checker, and GST boundary)  
**Task:** `M0-002` (companion `M0-02`)  
**Updated:** 2026-12-27

## 1. Entity & Isolation Boundary

- **One organization = one legal accounting entity** in V1.
- **Tenant-owned records:** carry `organization_id NOT NULL`, composite tenant-consistent FKs `(organization_id, parent_id)`, and `ENABLE` + `FORCE ROW LEVEL SECURITY` (`ADR-0004`).
- **Location scopes:** `ORG` (no location FK), `BRANCH` (`branch_id` only), `WAREHOUSE` (`warehouse_id` only; checked against active branch).
- **Django `PermissionsMixin` isolation (`ADR-0003`):** `is_staff`, `is_superuser`, `groups`, and `user_permissions` **never** grant tenant/organization access.
- **GST registration boundary (`PENDING` legal/tax confirmation in `M0-007`):** Branches may map to state-level GST registrations via `tax_registrations` in `M4` (not hardcoded onto `organizations`/`branches`).

## 2. Proposed Permission Catalogue (Seeded Allowlist — Pending Signoff)

| Module | Permission Codes |
|---|---|
| `tenancy` / `access` | `org.manage`, `branch.manage`, `warehouse.manage`, `member.invite`, `member.manage`, `role.manage`, `audit.read` |
| `configuration` | `config.read`, `config.draft`, `config.activate` |
| `masters` | `party.read`, `party.write`, `catalog.read`, `catalog.write`, `pricing.read`, `pricing.write`, `import.stage` |
| `inventory` | `stock.read`, `stock.reserve`, `stock.receive`, `stock.issue`, `stock.transfer.request`, `stock.transfer.approve`, `stock.adjust.request`, `stock.adjust.approve`, `stock.count.post` |
| `sales` | `quote.write`, `order.write`, `order.confirm`, `order.approve_credit`, `delivery.dispatch`, `sales_return.approve` |
| `procurement` | `po.write`, `po.approve`, `grn.post`, `bill.match`, `purchase_return.approve` |
| `finance` | `account.read`, `account.manage`, `period.close`, `journal.post`, `invoice.post`, `payment.post`, `payment.allocate`, `posting.reverse`, `report.read` |
| `taxation` | `tax.config.manage`, `tax.export`, `einvoice.submit`, `einvoice.cancel`, `ewaybill.submit` |

## 3. Proposed Role & Maker-Checker Matrix (Pending Owner Signoff)

| Role Preset | Primary Scope | Maker / Checker Restriction |
|---|---|---|
| `OWNER` | `ORG` | Full org access; audited on period close, reversal, role grant, and config activation |
| `ADMIN` | `ORG` | Users/roles/config/masters; cannot bypass accounting period lock or immutable ledger |
| `SALES_CLERK` | `BRANCH` | Creates quotes/orders; cannot approve own credit override or post GL reversal |
| `SALES_MANAGER` | `BRANCH` | Approves orders/credit limits within assigned branch; maker ≠ checker for credit override |
| `WAREHOUSE_CLERK` | `WAREHOUSE` | Picks/receives/counts assigned warehouse; cannot approve own stock adjustment |
| `WAREHOUSE_MANAGER` | `WAREHOUSE`/`BRANCH` | Approves counts/adjustments/transfers created by another user (maker ≠ checker) |
| `ACCOUNTANT` | `ORG` | Bills/invoices/payments/allocations/reports; maker ≠ checker for manual reversal/period close (if enabled by org policy) |
| `VIEWER` | Assigned scope | Read-only scoped selectors and authorized reports |

## 4. Break-Glass Support Access (`PENDING` Security Signoff)

- Explicit, time-bound, independently approved, scoped to one organization, and fully audited in `support_access_grants` + `audit_logs`.
- Zero standing platform-admin bypass of tenant RLS.
