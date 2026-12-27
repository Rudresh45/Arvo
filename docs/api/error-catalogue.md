# API Error Catalogue (`/api/v1`)

**Status:** Baseline verified against `backend/common/api/errors.py` and `backend/common/api/exception_handler.py` (`ADR-0001` §3, `spikes/m0/tests/test_m0_008_validators.py`)  
**Updated:** 2026-12-27

## Standard Envelope

Every non-2xx JSON response (DRF exceptions, Django `handler400`/`403`/`404`/`500`, and `CSRF_FAILURE_VIEW`) returns:

```json
{
  "error_code": "string",
  "message": "string",
  "field_errors": {},
  "request_id": "string"
}
```

## Registered Error Codes

| `error_code` | HTTP Status | Usage |
|---|---|---|
| `validation_error` | `400` | Invalid request payload, serializer field errors (including field named `detail`), malformed JSON (`ParseError`), Django `handler400` |
| `unauthorized` | `401` | Missing, invalid, expired, or revoked authentication session |
| `permission_denied` | `403` | Authenticated user lacks active membership, role permission, enabled module, or location grant; Django `handler403` |
| `csrf_failed` | `403` | Missing/invalid CSRF token (`CSRF_FAILURE_VIEW`; generic message, never leaks reason) |
| `not_found` | `404` | Missing resource or cross-tenant ID hidden via tenant scoping; Django `handler404` |
| `method_not_allowed` | `405` | Disallowed HTTP method on endpoint |
| `conflict` | `409` | Optimistic version conflict, idempotency hash mismatch, already-reversed posting, closed fiscal period, insufficient stock |
| `rate_limited` | `429` | Throttled request (`Retry-After` header preserved) |
| `internal_error` | `500` | Unhandled server error (generic message only; never leaks SQL/traces) |
| `service_unavailable` | `503` | Operational dependency unavailable (e.g. readiness DB check failure) |

*Note:* Domain-specific `error_code` subtypes (e.g. `idempotency_conflict`, `period_closed`, `insufficient_stock`) will be added additively during `M2`–`M4` with OpenAPI contract review.
