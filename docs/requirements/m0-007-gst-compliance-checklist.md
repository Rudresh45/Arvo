# M0-007 — Indian GST Eligibility, Numbering & Provider Sandbox Checklist

**Status:** `BLOCKED` (requires legal/tax review and approved provider sandbox credentials/budget before `M4`)  
**Task:** `M0-007` (companion `M0-04`)  
**Updated:** 2026-12-27

> **Safety rule (`AGENTS.md` §7):** No fake IRN/EWB generation, no auto-filed GST returns, no guessed tax rates, and no live tax/provider API calls without explicit owner approval and sandbox credentials.

## 1. Tax Policy & Eligibility Decisions Required

| Item | Question to Confirm With Tax Counsel / CA | Status |
|---|---|---|
| Supported V1 GST treatments | Intra-state (CGST+SGST), inter-state (IGST), exempt/nil-rated, B2B vs B2C, composite scheme exclusion, RCM scope, ITC eligibility flags | `PENDING` |
| HSN / SAC requirements | Mandatory digit length by turnover band and effective-date history | `PENDING` |
| Document numbering scope | Unique per `(organization, tax_registration, fiscal_year, doc_type, series)` — confirm statutory max length (`16` chars for GST invoice) and allowed separators | `PENDING` |
| E-Invoice (IRN) eligibility | Turnover threshold, mandatory vs voluntary tenant flag, cancellation window (e.g., 24h), credit/debit note coverage | `PENDING` |
| E-Way Bill (EWB) eligibility | Value threshold, state-specific overrides, transporter/vehicle fields, dispatch gating rules | `PENDING` |
| Unsupported cases to hard-block | SEZ/export/LUT, TCS/TDS under GST, ISD, e-commerce operator, multi-currency GST — confirm hard-block list | `PENDING` |
| Statutory retention | Retention duration for invoices, IRN/EWB payloads, audit trails, and GSTR working exports | `PENDING` |

## 2. Provider Sandbox Selection

| Criterion | Status |
|---|---|
| Candidate GSP / ASP provider selected | `PENDING` |
| Sandbox credentials & budget approved | `PENDING` |
| Provider idempotency / dedupe / lookup-before-retry API verified | `PENDING` |
| Timeout / `UNKNOWN` / `REGISTERED_NOT_POSTED` / rejection state handling verified | `PENDING` |
| Production credentials & live call approval | `BLOCKED` (not approved for V1 dev) |
