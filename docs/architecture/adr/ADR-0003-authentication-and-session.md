# ADR-0003 — Authentication, Sessions, and Identity Boundary

**Status:** Accepted (D-007 baseline; detailed security policy items pending signoff before M1 auth)  
**Date:** 2026-12-27  
**Task:** `M0-002` (referenced by `plan.md` `D-007`)

> **Provenance note:** Authored on `2026-12-27` to replace the missing file previously cited by `plan.md` (`D-007`, `M0-002`). This ADR reconciles approved `D-007` direction with the current codebase and does not claim historical signoff on the open policy items in Section 5.

## Context

Arvo separates **global user identity** (`users`, no `organization_id`) from **tenant-scoped memberships** (`memberships`, with `organization_id NOT NULL`). Two sign-in modes are required by the product architecture:
1. **Owner / email identity login:** Global normalized email (`email_normalized`) + password.
2. **Organization-scoped staff username login:** Organization identifier + `staff_username` (unique per organization on `memberships`) + password, supporting staff accounts without an email address.

Browser authentication uses Django server-side sessions behind Next.js App Router (`ADR-0002`), and membership resolution before tenant context is set coordinates with the `arvo_bootstrap` role proposed in [ADR-0004](ADR-0004-tenancy-rls-and-worker-roles.md).

## Decision (`D-007` Approved Baseline)

1. **HttpOnly cookie sessions:** Use Django database-backed server-side sessions (`SESSION_ENGINE = "django.contrib.sessions.backends.db"`) with `SESSION_COOKIE_HTTPONLY = True`, `SESSION_COOKIE_SECURE = True`, and `CSRF_COOKIE_SECURE = True` in production (`backend/config/settings/production.py`). Do not store long-lived bearer tokens in `localStorage`.
2. **CSRF protection:** Enforce Django CSRF protection and DRF `SessionAuthentication` on state-changing browser endpoints. All API error responses—including CSRF rejections, `404`, and `500`—must emit the [ADR-0001](ADR-0001-canonical-layout-and-conventions.md) JSON error envelope (`error_code`, `message`, `field_errors`, `request_id`).
3. **Dual login modes:**
   - **Owner / global email login:** Authenticates against normalized email (`email_normalized`) stored on `users`.
   - **Org-scoped staff username login:** Authenticates against `(organization, normalized staff_username)` resolved through `memberships` (`ADR-0004`); `email` and `email_normalized` remain nullable on `users`.
4. **Secure password reset:** Issue expiring, single-use reset tokens delivered via the approved transactional email adapter ([ADR-0002](ADR-0002-toolchain-and-infrastructure.md)). Never log tokens or reveal whether an email/account exists.
5. **Tenant-access isolation (non-negotiable):** Django's `PermissionsMixin` fields and tables (`is_staff`, `is_superuser`, `groups`, `user_permissions`) exist strictly for platform/admin tooling and **never** confer organization, branch, warehouse, or document access (`AGENTS.md` §6). Every tenant request requires active membership + role permission + enabled module + location grant + valid document state. Platform support access must be explicit, time-bound, audited, and independently approved.

## Current Baseline Alignment & Known Gaps (Fix Before M1 Auth)

[backend/apps/identity/models.py](../../../backend/apps/identity/models.py) already defines `identity.User` as `AUTH_USER_MODEL` ahead of `0001_initial`, with UUID PK, UTC timestamps, `version`, nullable `email`, nullable unique `email_normalized`, `is_email_verified`, `is_active`, and `is_staff`. [backend/config/settings/base.py](../../../backend/config/settings/base.py) sets `SESSION_COOKIE_HTTPONLY = True`, `SESSION_ENGINE = "django.contrib.sessions.backends.db"`, provisional `SESSION_COOKIE_SAMESITE = "Lax"`, `CSRF_COOKIE_SAMESITE = "Lax"`, and `MinimumLengthValidator` (`min_length = 10`).

Known implementation gaps tracked for remediation before live M1 authentication:
- Align `UserManager.create_user()` parameter name with `USERNAME_FIELD` (`email_normalized`) or explicitly reject ambiguous keyword arguments so callers cannot trigger duplicate-kwarg `TypeError`.
- Add database `CheckConstraint`s enforcing trimmed lowercase `email_normalized` (when non-null) and non-blank `email` (when non-null) so direct ORM/SQL writes cannot store case-variant duplicates.
- Guard authentication lookups so `None` / blank identifiers are rejected before calling `User.objects.get_by_natural_key()` (prevents `MultipleObjectsReturned` once multiple email-less staff users exist).
- Wire `CSRF_FAILURE_VIEW`, `handler404`, and `handler500` (currently unset in [base.py](../../../backend/config/settings/base.py) and [urls.py](../../../backend/config/urls.py)) to return the [ADR-0001](ADR-0001-canonical-layout-and-conventions.md) JSON error envelope.

## Open Security / Policy Decisions (Pending Owner Signoff Before M1 Auth)

- **Password hasher & password policy:** Choose `Argon2` (`argon2-cffi` dependency approval per [ADR-0002](ADR-0002-toolchain-and-infrastructure.md)) vs Django default `PBKDF2`, plus final minimum length / complexity rules.
- **Email verification & unverified uniqueness:** Decide whether login requires `is_email_verified = True` and resolve account-squatting risk from the current global `UNIQUE` constraint on `email_normalized` before verification.
- **Session lifetime & lifecycle:** Pin `SESSION_COOKIE_AGE`, sliding vs absolute expiry, idle timeout, and explicit rotation/revocation on login, logout, password change, privilege change, and membership suspension/revocation.
- **Cookie `SameSite` & origin topology:** Confirm final `SameSite` (`Lax` vs `Strict`) and same-site subdomain / reverse-proxy topology for Next.js + Django CSRF cookies.
- **MFA & brute-force controls:** Decide mandatory vs opt-in MFA scope (privileged/owner roles), recovery codes, per-IP/per-account rate limits, and lockout/backoff thresholds.
- **Pre-auth staff-username lookup:** Finalize the narrow `arvo_bootstrap` function/grant split for resolving `(organization, staff_username)` before authentication completes ([ADR-0004](ADR-0004-tenancy-rls-and-worker-roles.md) open follow-up).
- **Password reset mechanics:** Pin token TTL, single-use invalidation, rate limits, and transactional email adapter ([ADR-0002](ADR-0002-toolchain-and-infrastructure.md)).
- **RBAC & break-glass governance:** Complete the RBAC/maker-checker matrix and break-glass support workflow ([plan.md](../../../plan.md) §7, `M0-002`).

## Consequences & M1 Verification Criteria

- Single written boundary separating approved `D-007` mechanics from unresolved security policies; no M1 auth endpoint may ship until the Section 5 items relevant to that endpoint are approved.
- Required real-PostgreSQL verification before the M1 auth gate:
  - Cross-tenant login/session/API access denied (including for `is_superuser` / `is_staff` users without active tenant membership).
  - Case-variant duplicate emails rejected by database constraints on direct SQL/ORM writes.
  - Multiple email-less staff users (`email_normalized IS NULL`) coexist and authenticate cleanly via org-scoped `staff_username`, while blank/null `get_by_natural_key` paths fail safely.
  - Missing/invalid CSRF token, unknown routes (`404`), and unhandled errors (`500`) return the `ADR-0001` JSON envelope without leaking internals.
  - Session ID rotation on login and session invalidation on logout, password change, and membership revocation verified on PostgreSQL.
