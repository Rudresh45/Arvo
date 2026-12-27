# test_error_envelope.py - Verifies ADR-0001 error envelope mapping and secret redaction.
import json
from types import SimpleNamespace

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.http import Http404, HttpResponse
from django.middleware.csrf import CsrfViewMiddleware
from django.test import RequestFactory
from rest_framework import exceptions

from common.api.errors import (
    ConflictError,
    bad_request_view,
    csrf_failure_view,
    not_found_view,
    permission_denied_view,
    server_error_view,
)
from common.api.exception_handler import arvo_exception_handler


def _ctx(request_id: str = "req-123") -> dict[str, object]:
    return {"request": SimpleNamespace(request_id=request_id)}


def test_app_error_maps_to_standard_envelope() -> None:
    response = arvo_exception_handler(
        ConflictError("Version conflict.", field_errors={"version": ["Stale version."]}),
        _ctx(),
    )
    assert response.status_code == 409
    assert response.data == {
        "error_code": "conflict",
        "message": "Version conflict.",
        "field_errors": {"version": ["Stale version."]},
        "request_id": "req-123",
    }


def test_drf_validation_error_maps_field_errors_including_detail_field() -> None:
    response = arvo_exception_handler(
        exceptions.ValidationError({"code": ["This field is required."]}),
        _ctx("req-456"),
    )
    assert response.status_code == 400
    assert response.data["error_code"] == "validation_error"
    assert response.data["request_id"] == "req-456"
    assert "code" in response.data["field_errors"]

    detail_field_resp = arvo_exception_handler(
        exceptions.ValidationError({"detail": ["This field is required."]}),
        _ctx("req-detail"),
    )
    assert detail_field_resp.status_code == 400
    assert detail_field_resp.data == {
        "error_code": "validation_error",
        "message": "Invalid request data.",
        "field_errors": {"detail": ["This field is required."]},
        "request_id": "req-detail",
    }

    list_resp = arvo_exception_handler(
        exceptions.ValidationError(["Bad input."]),
        _ctx("req-list"),
    )
    assert list_resp.status_code == 400
    assert list_resp.data["field_errors"] == {"non_field_errors": ["Bad input."]}

    bare_detail_resp = arvo_exception_handler(
        exceptions.ValidationError({"detail": "Explicit validation failure."}),
        _ctx("req-bare-detail"),
    )
    assert bare_detail_resp.status_code == 400
    assert bare_detail_resp.data == {
        "error_code": "validation_error",
        "message": "Explicit validation failure.",
        "field_errors": {},
        "request_id": "req-bare-detail",
    }


def test_standard_django_and_drf_exceptions_map_with_headers() -> None:
    r404 = arvo_exception_handler(Http404("hidden"), _ctx("r-404"))
    assert r404.status_code == 404
    assert r404.data["error_code"] == "not_found"
    assert r404.data["request_id"] == "r-404"

    r403 = arvo_exception_handler(DjangoPermissionDenied("hidden"), _ctx("r-403"))
    assert r403.status_code == 403
    assert r403.data["error_code"] == "permission_denied"

    r401 = arvo_exception_handler(exceptions.NotAuthenticated(), _ctx("r-401"))
    assert r401.status_code == 401
    assert r401.data["error_code"] == "unauthorized"

    r405 = arvo_exception_handler(exceptions.MethodNotAllowed("DELETE"), _ctx("r-405"))
    assert r405.status_code == 405
    assert r405.data["error_code"] == "method_not_allowed"

    r429 = arvo_exception_handler(exceptions.Throttled(wait=30), _ctx("r-429"))
    assert r429.status_code == 429
    assert r429.data["error_code"] == "rate_limited"
    assert r429.headers.get("Retry-After") == "30"

    r_parse = arvo_exception_handler(exceptions.ParseError("JSON parse error"), _ctx("r-parse"))
    assert r_parse.status_code == 400
    assert r_parse.data["error_code"] == "validation_error"


def test_unhandled_exception_does_not_leak_internal_details_or_require_request_id() -> None:
    response = arvo_exception_handler(RuntimeError("SELECT * FROM secret_table"), _ctx("req-789"))
    assert response.status_code == 500
    assert response.data == {
        "error_code": "internal_error",
        "message": "An unexpected error occurred.",
        "field_errors": {},
        "request_id": "req-789",
    }

    no_id = arvo_exception_handler(RuntimeError("boom"), {"request": SimpleNamespace()})
    assert no_id.status_code == 500
    assert no_id.data["request_id"] == ""


def test_django_json_error_and_csrf_handlers_emit_standard_envelope() -> None:
    rf = RequestFactory()
    for handler, expected_status, expected_code in (
        (bad_request_view, 400, "validation_error"),
        (permission_denied_view, 403, "permission_denied"),
        (not_found_view, 404, "not_found"),
    ):
        req = rf.get("/api/v1/x/")
        req.request_id = "req-h"
        resp = handler(req, RuntimeError("internal secret"))
        body = json.loads(resp.content)
        assert resp.status_code == expected_status
        assert body["error_code"] == expected_code
        assert body["field_errors"] == {}
        assert body["request_id"] == "req-h"
        assert resp["X-Request-ID"] == "req-h"
        assert "internal secret" not in body["message"]

    req_500 = rf.get("/api/v1/x/")
    req_500.request_id = "req-500"
    resp_500 = server_error_view(req_500)
    assert resp_500.status_code == 500
    assert resp_500["X-Request-ID"] == "req-500"
    assert json.loads(resp_500.content) == {
        "error_code": "internal_error",
        "message": "An unexpected error occurred.",
        "field_errors": {},
        "request_id": "req-500",
    }

    req_csrf = rf.post("/api/v1/x/")
    req_csrf.request_id = "req-csrf"
    resp_csrf = csrf_failure_view(req_csrf, reason="CSRF cookie missing secret")
    body_csrf = json.loads(resp_csrf.content)
    assert resp_csrf.status_code == 403
    assert body_csrf["error_code"] == "csrf_failed"
    assert body_csrf["field_errors"] == {}
    assert "secret" not in body_csrf["message"]
    assert body_csrf["request_id"] == "req-csrf"
    assert resp_csrf["X-Request-ID"] == "req-csrf"

    mw_req = rf.post("/api/v1/x/")
    mw_req.request_id = "req-mw-csrf"
    mw_resp = CsrfViewMiddleware(lambda _req: HttpResponse("ok")).process_view(
        mw_req, lambda _req: HttpResponse("ok"), (), {}
    )
    assert mw_resp is not None
    assert mw_resp.status_code == 403
    assert json.loads(mw_resp.content) == {
        "error_code": "csrf_failed",
        "message": "CSRF verification failed.",
        "field_errors": {},
        "request_id": "req-mw-csrf",
    }
    assert mw_resp["X-Request-ID"] == "req-mw-csrf"
