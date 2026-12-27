# M0-001 — Discovery, Pilot Scope, and Sample Checklist

**Status:** `BLOCKED` (DRAFT template — awaiting distributor/retail interviews, anonymized samples, and owner signoff)  
**Task:** `M0-001` (companion `M0-01`)  
**Updated:** 2026-12-27

## 1. Purpose

Capture real-world operational inputs from representative Indian building-materials distributors (and one retail candidate for `M7` sizing) before freezing V1 scope, workflow rules, and the second versioned industry template.

## 2. Interview Checklist (External Action Required)

| Participant | Status | Key Questions to Capture |
|---|---|---|
| Distributor 1 (building materials wholesale) | `PENDING` | SKU/variant count, UOM conversions (bags/tons/sq.ft/boxes), branches/warehouses, credit terms, partial GRN/dispatch frequency, peak orders/day |
| Distributor 2 (distinct wholesale config) | `PENDING` | Differences from Distributor 1 (drives 2nd approved template), approval hierarchy, freight/discount handling, returns/damage policy |
| Retail candidate (`M7` sizing only) | `PENDING` | Counter checkout volume, cash/UPI/card split, thermal receipt requirements, GST invoice vs B2C receipt volume |

## 3. Anonymized Sample Documents Required

- [ ] Quotation
- [ ] Purchase Order (PO)
- [ ] Goods Receipt Note (GRN)
- [ ] Tax Invoice (B2B and B2C examples if applicable)
- [ ] Delivery Challan / Dispatch Note
- [ ] Sales Return / Credit Note & Purchase Return / Debit Note
- [ ] Payment Receipt / Supplier Payment Advice & Aging Report
- [ ] Sample Tally export / CSV/XLSX master sheet (for `M5` import mapping)

*Security rule:* Strip real GSTINs, PANs, phone numbers, addresses, and bank details before committing any sample.

## 4. Proposed V1 Scope Boundary (Pending Owner Signoff)

- **In V1:** Multi-tenant Indian building-materials distribution & wholesale, one legal accounting entity per organization, scoped branches/warehouses, INR only, 2 approved versioned templates, identity/RBAC, masters, stock, procurement, sales, finance, approved Indian GST cases only, staged CSV/XLSX/Tally file imports, reports, responsive web UI, isolated synthetic demo.
- **Explicitly Deferred (requires separate ADR & approval):** Retail POS (`M7`), native mobile (React Native/Expo), AI/RAG, arbitrary custom entities/workflow builders, live Tally/SAP integrations, manufacturing, HR/payroll, multi-currency, bank feeds, microservices, Redis/Celery/Kafka/OpenSearch.

## 5. Second Approved Industry Template

- **Template 1:** Building-materials distribution / wholesale (baseline).
- **Template 2:** `PENDING` owner selection from interviews (distinct supported configuration using the same allowlisted `module_registry`).

## 6. Pilot Metrics & Volumes (Fill From Interviews)

| Metric | Target / Observed Value |
|---|---|
| Pilot organizations (max 3) | `PENDING` |
| Active SKUs per org | `PENDING` |
| Branches / warehouses per org | `PENDING` |
| Orders / dispatches / invoices per day | `PENDING` |
| Target p95 API latency (measured in `M6`) | `PENDING` |
| RPO / RTO targets (`M0-006`) | `PENDING` |
