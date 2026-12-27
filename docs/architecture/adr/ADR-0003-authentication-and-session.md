# ADR-0003 — Authentication, Sessions, and Identity Boundary

**Status:** Accepted (D-007 baseline; detailed security policy items pending signoff before M1 auth)  
**Date:** 2026-12-27  
**Task:** `M0-002` (referenced by `plan.md` `D-007`)

> **Provenance note:** Authored on `2026-12-27` to replace the missing file previously cited by `plan.md` (`D-007`, `M0-002`). This ADR reconciles approved `D-007` direction with the current codebase and does not claim historical signoff on the open policy items under **Open Security / Policy Decisions**.

## Context

Arvo separates **global user identity** (`users`, no `organization_id`) from **tenant-scoped memberships** (`memberships`, with `organization_id NOT NULL`). Two sign-in modes are required by the product architecture:
1. **Owner / email identity login:** Global normalized email (`email_normalized`) + password.
2. **Organization-scoped staff username login:** Organization identifier + normalized `staff_username` (partial unique per organization on `memberships` where not null) + password, supporting staff accounts without an email address.

Browser authentication uses Django server-side sessions behind Next.js App Router ([ADR-0002](ADR-0002-toolchain-and-infrastructure.md)), and membership resolution before tenant context is set coordinates with the `arvo_bootstrap` role proposed in [ADR-0004](ADR-0004-tenancy-rls-and-worker-roles.md).

## Decision (`D-007` Approved Baseline)

1. **HttpOnly cookie sessions:** Use Django database-backed server-side sessions (`SESSION_ENGINE = "django.contrib.sessions.backends.db"`) with `SESSION_COOKIE_HTTPONLY = True`, explicit `SameSite` policy (currently provisional `"Lax"`), and `SESSION_COOKIE_SECURE = True` / `CSRF_COOKIE_SECURE = True` in production (`backend/config/settings/production.py`). Do not store long-lived bearer tokens in `localStorage`.
2. **CSRF protection:** Enforce Django CSRF protection and DRF `SessionAuthentication` on state-changing browser endpoints. Because DRF's `APIView.as_view()` wraps views in `csrf_exempt` and `SessionAuthentication` enforces CSRF only for authenticated users, unauthenticated state-changing auth endpoints (login, password reset) implemented as DRF views must explicitly apply `csrf_protect` (or be plain Django views). All API error responses—including CSRF rejections, `400`, `403`, `404`, and `500`—must emit the [ADR-0001](ADR-0001-canonical-layout-and-conventions.md) JSON error envelope (`error_code`, `message`, `field_errors`, `request_id`).
3. **Dual login modes (non-enumerating):**
   - **Owner / global email login:** Authenticates against normalized email (`email_normalized`) stored on `users`.
   - **Org-scoped staff username login:** Authenticates against `(organization, normalized staff_username)` resolved through `memberships` (partial unique where non-null; [ADR-0004](ADR-0004-tenancy-rls-and-worker-roles.md)); `email` and `email_normalized` remain nullable on `users`.
   - Both modes must return a generic invalid-credential response so callers cannot distinguish unknown organization, unknown username/email, or wrong password.
4. **Secure password reset:** Issue expiring, single-use reset tokens delivered via the approved transactional email adapter ([ADR-0002](ADR-0002-toolchain-and-infrastructure.md)). Never log tokens or reveal whether an email/account exists.
5. **Tenant-access isolation (non-negotiable):** Django's `PermissionsMixin` fields and tables (`is_staff`, `is_superuser`, `groups`, `user_permissions`) exist strictly for platform/admin tooling and **never** confer organization, branch, warehouse, or document access (`AGENTS.md` §6). Every tenant request requires active membership + role permission + enabled module + location grant + valid document state. Platform support access must be explicit, time-bound, audited, and independently approved.

## Current Baseline Alignment & Known Gaps (Fix Before M1 Auth)

[backend/apps/identity/models.py](../../../backend/apps/identity/models.py) already defines `identity.User` as `AUTH_USER_MODEL` ahead of `0001_initial`, with UUID PK, UTC timestamps, `version`, nullable `email`, nullable unique `email_normalized`, `is_email_verified`, `is_active`, and `is_staff`. [backend/config/settings/base.py](../../../backend/config/settings/base.py) sets `SESSION_COOKIE_HTTPONLY = True`, `SESSION_ENGINE = "django.contrib.sessions.backends.db"`, provisional `SESSION_COOKIE_SAMESITE = "Lax"`, `CSRF_COOKIE_SAMESITE = "Lax"`, and `MinimumLengthValidator` (`min_length = 10`).

Remediation status for baseline identity and error-handler gaps (unit-tested; live PostgreSQL constraint verification pending):
- `UserManager.create_user()` is now aligned to `USERNAME_FIELD` (`email_normalized`), preserves blank-email fallback, and rejects conflicting `email` vs `email_normalized` values.
- Additive migration `0002_user_users_email_normalized_canonical_and_more.py` (preserving `0001_initial.py`) adds `Lower(Trim("email_normalized"))` and `Trim("email")` check constraints; note PostgreSQL `BTRIM()` strips ASCII spaces (`0x20`) only, so non-space whitespace parity may be tightened later.
- `UserManager.get_by_natural_key()` rejects `None` (which would match multiple `NULL` rows) and blank/whitespace values with `User.DoesNotExist` before querying.
- `CSRF_FAILURE_VIEW`, `handler400`, `handler403`, `handler404`, and `handler500` are wired in [base.py](../../../backend/config/settings/base.py) and [urls.py](../../../backend/config/urls.py) to emit the [ADR-0001](ADR-0001-canonical-layout-and-conventions.md) JSON error envelope without leaking exception or CSRF reasons.

## Open Security / Policy Decisions (Pending Owner Signoff Before M1 Auth)

- **Password hasher & password policy:** Choose `Argon2` (`argon2-cffi` dependency approval per [ADR-0002](ADR-0002-toolchain-and-infrastructure.md)) vs Django default `PBKDF2`, plus final minimum length / complexity rules.
- **Email verification & unverified uniqueness:** Decide whether login requires `is_email_verified = True` and resolve account-squatting risk from the current global `UNIQUE` constraint on `email_normalized` before verification.
- **Session lifetime, lifecycle & `user_sessions` reconciliation:** Pin `SESSION_COOKIE_AGE`, sliding vs absolute expiry, idle timeout, and explicit rotation/revocation on login, logout, password change, privilege change, and membership suspension/revocation. Decide whether companion table `user_sessions` (`user_id`, `session_digest`, `revoked_at` in `Arvo_ERP_Database_Design.md`) is retained alongside `django_session` (which lacks a `user_id` column/index) for targeted per-device / logout-everywhere revocation, or superseded by `django_session` + `get_session_auth_hash()` + per-request membership/session-epoch checks.
- **Cookie `SameSite` & origin topology:** Confirm final `SameSite` (`Lax` vs `Strict`) and same-site subdomain / reverse-proxy topology for Next.js + Django CSRF cookies.
- **MFA & brute-force controls:** Decide mandatory vs opt-in MFA scope (privileged/owner roles), recovery codes, per-IP/per-account rate limits, and lockout/backoff thresholds.
- **Pre-auth staff-username lookup:** Finalize the narrow `arvo_bootstrap` function/grant split for resolving `(organization, staff_username)` before authentication completes ([ADR-0004](ADR-0004-tenancy-rls-and-worker-roles.md) open follow-up).
- **Password reset mechanics:** Pin token TTL, single-use invalidation, rate limits, and transactional email adapter ([ADR-0002](ADR-0002-toolchain-and-infrastructure.md)).
- **RBAC & break-glass governance:** Complete the RBAC/maker-checker matrix and break-glass support workflow ([plan.md](../../../plan.md) §7, `M0-002`).

## Consequences & M1 Verification Criteria

- Single written boundary separating approved `D-007` mechanics from unresolved security policies; no M1 auth endpoint may ship until the **Open Security / Policy Decisions** relevant to that endpoint are approved.
- Required real-PostgreSQL verification before the M1 auth gate:
  - Cross-tenant login/session/API access denied (including for `is_superuser` / `is_staff` users without active tenant membership).
  - Case-variant duplicate emails rejected by database constraints on direct SQL/ORM writes.
  - Multiple email-less staff users (`email_normalized IS NULL`) coexist and authenticate cleanly via org-scoped `staff_username`, while blank/null `get_by_natural_key` paths fail safely.
  - Missing/invalid CSRF token, unknown routes (`404`), and unhandled errors (`500`) return the `ADR-0001` JSON envelope without leaking internals.
  - Session ID rotation on login and session invalidation on logout, password change, and membership revocation verified on PostgreSQL.
