# ADR-0001 — Canonical Layout, Task IDs, Error Envelope, and Coding Rules

**Status:** Accepted  
**Date:** 2026-12-25  
**Task:** `M0-008` (applies across all milestones)

## Context

The companion design documents differed on directory naming (`frontend/src/` vs `frontend/app/`, `backend/common/` vs omitted, `docs/testing/` vs `docs/tests/`), task IDs (`M0-001` vs `M0-01`), error envelope keys (`code` vs `error_code`), and inline comment rules (`AGENTS.md` §11 vs Ponytail `shortcut:` comments).

## Decision

1. **Canonical repository layout:** Adopt `backend/common/`, `frontend/src/`, `docs/testing/evidence/`, and `docs/releases/` as defined in root `AGENTS.md` §5 and `Arvo_ERP_System_Design_and_Folder_Structure.md` §3. Create directories progressively; do not create empty future apps or `mobile/`.
2. **Task IDs:** Use the authoritative `M0-001` three-digit scheme across `plan.md`, ADRs, PRs, and test evidence. Companion two-digit IDs (`M0-01`..`M0-09`) are mapped in `plan.md` §4 only for traceability.
3. **API error envelope:** Standardize `/api/v1` error responses on:
   ```json
   {
     "error_code": "string",
     "message": "string",
     "field_errors": {},
     "request_id": "string"
   }
   ```
   Never leak SQL traces, debug details, credentials, or cross-tenant existence.
4. **Hybrid coding style:** Follow `AGENTS.md` §5.1 — framework-native classes for Django/DRF, pure typed functions for selectors/calculations/commands, small `Protocol`-backed classes for interchangeable adapters/strategies, frozen dataclasses for immutable DTOs, pytest functions, and React function components with hooks.
5. **Comments:** `AGENTS.md` §11 overrides the Ponytail `shortcut:` comment convention. Human-maintained source files contain exactly one concise 10–15 word header comment (filename + purpose) and no other inline/block comments or docstrings. Preserve mandatory shebangs, encoding declarations, licenses, framework directives, and tooling annotations. Record known shortcuts/limits in ADRs or `plan.md`.

## Consequences

- Single unambiguous convention before `M1` scaffolding.
- Any reference to `code` (instead of `error_code`) or `frontend/app/` in older companion docs is superseded by this ADR.
