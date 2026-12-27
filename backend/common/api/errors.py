# errors.py - Defines typed application errors, envelope serializer, and Django JSON handlers.
from typing import Any

from django.http import HttpRequest, JsonResponse
from rest_framework import serializers


class ErrorEnvelopeSerializer(serializers.Serializer):
    error_code = serializers.CharField()
    message = serializers.CharField()
    field_errors = serializers.DictField(child=serializers.JSONField())
    request_id = serializers.CharField()


class AppError(Exception):
    error_code = "internal_error"
    status_code = 500
    default_message = "An unexpected error occurred."

    def __init__(
        self,
        message: str | None = None,
        *,
        error_code: str | None = None,
        field_errors: dict[str, Any] | None = None,
        status_code: int | None = None,
    ) -> None:
        self.message = message or self.default_message
        if error_code is not None:
            self.error_code = error_code
        if status_code is not None:
            self.status_code = status_code
        self.field_errors = field_errors or {}
        super().__init__(self.message)


class ValidationAppError(AppError):
    error_code = "validation_error"
    status_code = 400
    default_message = "Invalid request data."


class UnauthorizedError(AppError):
    error_code = "unauthorized"
    status_code = 401
    default_message = "Authentication required."


class PermissionDeniedError(AppError):
    error_code = "permission_denied"
    status_code = 403
    default_message = "You do not have permission to perform this action."


class NotFoundError(AppError):
    error_code = "not_found"
    status_code = 404
    default_message = "Requested resource was not found."


class ConflictError(AppError):
    error_code = "conflict"
    status_code = 409
    default_message = "Request conflicts with current resource state."


class ServiceUnavailableError(AppError):
    error_code = "service_unavailable"
    status_code = 503
    default_message = "Service is temporarily unavailable."


def build_error_envelope(
    *,
    error_code: str,
    message: str,
    request_id: str,
    field_errors: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "error_code": error_code,
        "message": message,
        "field_errors": field_errors if field_errors is not None else {},
        "request_id": request_id,
    }


def _json_error_response(
    request: HttpRequest,
    *,
    status_code: int,
    error_code: str,
    message: str,
) -> JsonResponse:
    request_id = str(getattr(request, "request_id", ""))
    payload = build_error_envelope(
        error_code=error_code,
        message=message,
        field_errors={},
        request_id=request_id,
    )
    response = JsonResponse(payload, status=status_code)
    if request_id:
        response["X-Request-ID"] = request_id
    return response


def bad_request_view(request: HttpRequest, exception: Exception | None = None) -> JsonResponse:
    return _json_error_response(
        request,
        status_code=400,
        error_code="validation_error",
        message="Invalid request data.",
    )


def permission_denied_view(request: HttpRequest, exception: Exception | None = None) -> JsonResponse:
    return _json_error_response(
        request,
        status_code=403,
        error_code="permission_denied",
        message="You do not have permission to perform this action.",
    )


def not_found_view(request: HttpRequest, exception: Exception | None = None) -> JsonResponse:
    return _json_error_response(
        request,
        status_code=404,
        error_code="not_found",
        message="Requested resource was not found.",
    )


def server_error_view(request: HttpRequest) -> JsonResponse:
    return _json_error_response(
        request,
        status_code=500,
        error_code="internal_error",
        message="An unexpected error occurred.",
    )


def csrf_failure_view(request: HttpRequest, reason: str = "") -> JsonResponse:
    return _json_error_response(
        request,
        status_code=403,
        error_code="csrf_failed",
        message="CSRF verification failed.",
    )
