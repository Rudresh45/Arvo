# test_error_envelope.py - Verifies ADR-0001 error envelope mapping and secret redaction.
from types import SimpleNamespace

from rest_framework import exceptions

from common.api.errors import ConflictError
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


def test_drf_validation_error_maps_field_errors() -> None:
    response = arvo_exception_handler(
        exceptions.ValidationError({"code": ["This field is required."]}),
        _ctx("req-456"),
    )
    assert response.status_code == 400
    assert response.data["error_code"] == "validation_error"
    assert response.data["request_id"] == "req-456"
    assert "code" in response.data["field_errors"]


def test_unhandled_exception_does_not_leak_internal_details() -> None:
    response = arvo_exception_handler(RuntimeError("SELECT * FROM secret_table"), _ctx("req-789"))
    assert response.status_code == 500
    assert response.data == {
        "error_code": "internal_error",
        "message": "An unexpected error occurred.",
        "field_errors": {},
        "request_id": "req-789",
    }
