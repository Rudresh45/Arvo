# Arvo ERP: Screen Inventory

A screen is built only when its endpoints exist in the verified OpenAPI schema. Routes sit under `/workspace/[orgSlug]` except sign-in. Names follow the backend if they differ.

| Milestone | Screen | Route | Key content |
|---|---|---|---|
| M1 | Sign in | /login | Credentials, invalid and locked states |
| M1 | Organization selection | /select-organization | Memberships only |
| M1 | Onboarding | /onboarding | Template, business, branch, warehouse, review |
| M1 | Staff and roles | /settings/access | Invite, roles, branch and warehouse grants |
| M1 | Configuration | /settings/configuration | Preview, compare, activate |
| M1 | Masters | /masters/{customers,suppliers,products,units,warehouses,price-lists} | List, detail, form |
| M2 | Stock | /inventory | On hand, reserved, available, movements |
| M2 | Quick purchase | /purchases/quick | Supplier, lines, warehouse |
| M2 | Quick sale | /sales/quick | Customer, lines, server totals |
| M2 | Payments | /finance/payments | Open items, allocation |
| M2 | Reports | /reports | Stock, trial balance, AR and AP aging |
| M3 | Quotations and orders | /sales/{quotations,orders} | Editor, confirm, document trail |
| M3 | Purchasing | /purchases/{orders,receipts,bills} | Approval, partial receipt, matching |
| M3 | Dispatch and returns | /sales/{deliveries,returns} | Partial quantities, source links |
| M3 | Approvals | /approvals | Decision context, reason |
| M4 | Accounting and tax | /finance | P&L, balance sheet, period close, approved tax status |
| M5 | Imports and dashboard | /imports, / | Validation preview, real work queues |

Every screen covers the states in `design.md` section 7 and hides actions the user is not permitted to take.
