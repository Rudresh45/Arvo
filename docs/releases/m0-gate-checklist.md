# M0-009 — M0 Gate Readiness Checklist

**Gate Status:** `BLOCKED` (Do NOT mark PASS or begin M1 business features until all required items below are signed off with evidence)  
**Task:** `M0-009`  
**Updated:** 2026-12-27

| ID | Deliverable | Current Status | Evidence / Missing Input |
|---|---|---|---|
| `M0-001` | Discovery interviews, samples, KPIs, signed V1 scope, 2nd template | `BLOCKED` | Draft template: [m0-001-discovery-and-scope.md](../requirements/m0-001-discovery-and-scope.md) — external interviews & owner signoff required |
| `M0-002` | Tenancy/auth ADR, RBAC/maker-checker matrix, GST boundary | `PARTIAL` | [ADR-0003](../architecture/adr/ADR-0003-authentication-and-session.md), [ADR-0004](../architecture/adr/ADR-0004-tenancy-rls-and-worker-roles.md), draft [m0-002-rbac-and-gst-boundary.md](../requirements/m0-002-rbac-and-gst-boundary.md) — owner/security signoff required |
| `M0-003` | CA-approved accounting policies & golden fixture | `BLOCKED` | Draft [m0-003-accounting-policy-draft.md](../requirements/m0-003-accounting-policy-draft.md) + synthetic unit-tested `spikes/m0/golden_fixture.py` — qualified CA signoff required |
| `M0-004` | Live PG 18.7 RLS, FK, `fn_owner`, dispatcher spike | `READY_FOR_DB` | SQL + 6 tests ready & reviewed (`spikes/m0/tests/test_rls_pg.py`) — isolated `ARVO_SPIKE_*_DSN` credentials required |
| `M0-005` | Live PG 18.7 Decimal posting, locking, reversal, idempotency spike | `READY_FOR_DB` | SQL + Python + 6 unit passing + 7 PG tests ready — isolated `ARVO_SPIKE_*_DSN` credentials required |
| `M0-006` | Toolchain lock, live PG compatibility & infra ADRs | `PARTIAL` | [ADR-0002](../architecture/adr/ADR-0002-toolchain-and-infrastructure.md), [m0-006-compatibility.md](../testing/evidence/m0-006-compatibility.md), draft [ADR-0005](../architecture/adr/ADR-0005-infrastructure-decisions-draft.md) — live PG & infra choices required |
| `M0-007` | Tax eligibility, Indian GST cases, numbering, IRN/EWB sandbox | `BLOCKED` | Draft [m0-007-gst-compliance-checklist.md](../requirements/m0-007-gst-compliance-checklist.md) — legal/tax review & sandbox credentials required |
| `M0-008` | V1 table subset, phase-order fixes, state enums, error catalogue | `PARTIAL` | [v1-schema-and-phase-order.md](../database/v1-schema-and-phase-order.md), [error-catalogue.md](../api/error-catalogue.md), `spikes/m0/tests/test_m0_008_validators.py` (4/4 pass) — conditional tables await `M0-001`/`003` |
| `D-010` | Early `backend/` bootstrap exception decision | `PENDING OWNER CONFIRMATION` | `plan.md` `D-010` |
| `D-011` | External `docs/07-implementation-plan.md` import vs supersession | `RECORDED` | `plan.md` `D-011` |
