# errors.py - Defines typed application errors and standard error envelope builder.
from typing import Any


class AppError(Exception):
    error_code = "internal_error"
    status_code = 500
    default_message = "An unexpected error occurred."

    def __init__(
        self,
        message: str | None = None,
        *,
        error_code: str | None = None,
        field_errors: dict[str, list[str]] | None = None,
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
