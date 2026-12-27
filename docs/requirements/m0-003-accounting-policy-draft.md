# M0-003 — Accounting Policy Draft & CA Signoff Checklist

**Status:** `BLOCKED` (DRAFT — requires qualified Chartered Accountant review and written signoff before `M2`)  
**Task:** `M0-003` (companion `M0-03`, `M0-07`)  
**Updated:** 2026-12-27

> **Warning:** The pure-Python trace in `spikes/m0/golden_fixture.py` and `spikes/m0/tests/test_golden_fixture.py` uses **synthetic pre-tax placeholder accounts** solely to verify Decimal arithmetic and reconciliation invariants. It does **not** constitute CA-approved accounting, costing, or tax policy.

## 1. Policies Requiring Qualified CA Decision

| Policy Area | Proposed Baseline Question | CA Decision | Signoff Date |
|---|---|---|---|
| **Chart of Accounts (COA)** | Standard Indian trading/distribution COA codes, control accounts (AR, AP, Inventory, GRNI, Delivered-Not-Invoiced, GST Output/Input) | `PENDING` | — |
| **Inventory Costing** | Moving weighted average per `(organization, warehouse, variant)` vs org-wide; exact rounding (`ROUND_HALF_UP`, 2 dp money / 6 dp qty); residual value clearance on zero qty | `PENDING` | — |
| **Negative Stock** | Strictly forbidden in V1 (`on_hand >= 0`, `reserved <= on_hand`) | `PENDING` | — |
| **Receipt & GRNI** | Receipt posts `Dr Inventory / Cr GRNI`; Supplier Bill clears `Dr GRNI / Cr AP`; Purchase Price Variance (PPV) routed to variance account or inventory capitalization | `PENDING` | — |
| **Dispatch, COGS & Revenue Timing** | `Dr COGS / Cr Inventory` at dispatch (or interim Delivered-Not-Invoiced until invoice?); `Dr AR / Cr Revenue` at invoice | `PENDING` | — |
| **Returns & Reversals** | Sales return cost basis (original dispatch cost vs current moving average); damaged/scrap write-off account; linked reversal period rule (open original period vs current open period) | `PENDING` | — |
| **Credit Limits & Holds** | Exposure definition (open AR + uninvoiced confirmed orders − unapplied advances); override approval rules | `PENDING` | — |
| **Advances, Overpayments & Refunds** | Unapplied customer receipts/vendor advances account, allocation rules, refund reversal flow | `PENDING` | — |
| **Freight, Discounts & Round-Off** | Trade vs cash discount accounting, freight capitalization vs expense, invoice round-off tolerance & account | `PENDING` | — |
| **Fiscal Periods & Close** | April–March FY default; hard close blocking backdated posting; year-end closing entry treatment; reopen policy (if any) | `PENDING` | — |
| **Opening Balances** | Staged opening stock/AR/AP/GL cutover mapped against Opening Balance Equity control account; reconciliation signoff | `PENDING` | — |

## 2. Synthetic Golden Trace (Pre-Tax Placeholder — For CA Review)

Implemented and unit-verified in `spikes/m0/golden_fixture.py` (`spikes/m0/tests/test_golden_fixture.py`):

1. Opening: 100 @ `100.00` = `10,000.00` (`Dr Inventory / Cr Opening Equity`)
2. GRN: 50 @ `130.00` = `6,500.00` (`Dr Inventory / Cr GRNI`) → `on_hand=150`, `avg=110.00`
3. Supplier bill: `6,500.00` (`Dr GRNI / Cr AP`) → `GRNI=0.00`, `AP=6,500.00`
4. Order reserve: 60 units → `available=90` (no GL)
5. Dispatch: 60 @ `110.00` = `6,600.00` (`Dr COGS / Cr Inventory`) → `on_hand=90`, `value=9,900.00`
6. Invoice: 60 @ `200.00` = `12,000.00` (`Dr AR / Cr Revenue`, pre-tax synthetic)
7. Customer partial payment: `5,000.00` (`Dr Cash / Cr AR`) → `AR=7,000.00`
8. Sales return: 10 units (`Dr Revenue Returns / Cr AR 2,000.00`; `Dr Inventory / Cr COGS 1,100.00`) → `on_hand=100`, `value=11,000.00`, `AR=5,000.00`
9. Supplier partial payment: `4,000.00` (`Dr AP / Cr Cash`) → `AP=2,500.00`, `Cash=1,000.00`

Expected totals: `SUM(Dr) = SUM(Cr) = 53,700.00`; `Inventory GL = 11,000.00 = Subledger Value`; `GRNI = 0.00`; `AR = 5,000.00`; `AP = 2,500.00`; `Net Profit (pre-tax) = 4,500.00`.

*Action required:* Qualified CA to replace synthetic accounts/rules above with approved mappings including GST, rounding, PPV, and return-cost treatment before `M2` begins.
