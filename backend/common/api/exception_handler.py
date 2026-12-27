# exception_handler.py - Maps exceptions to the approved ADR-0001 JSON error envelope.
import logging
from typing import Any

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.http import Http404
from rest_framework import exceptions, status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from common.api.errors import AppError, build_error_envelope

logger = logging.getLogger(__name__)

STATUS_ERROR_CODES = {
    status.HTTP_400_BAD_REQUEST: "validation_error",
    status.HTTP_401_UNAUTHORIZED: "unauthorized",
    status.HTTP_403_FORBIDDEN: "permission_denied",
    status.HTTP_404_NOT_FOUND: "not_found",
    status.HTTP_405_METHOD_NOT_ALLOWED: "method_not_allowed",
    status.HTTP_409_CONFLICT: "conflict",
    status.HTTP_429_TOO_MANY_REQUESTS: "rate_limited",
    status.HTTP_503_SERVICE_UNAVAILABLE: "service_unavailable",
}


def _extract_request_id(context: dict[str, Any]) -> str:
    request = context.get("request")
    return str(getattr(request, "request_id", ""))


def _normalize_detail(data: Any) -> tuple[str, dict[str, Any]]:
    if isinstance(data, dict):
        if "detail" in data and len(data) == 1 and not isinstance(data["detail"], (list, dict)):
            return str(data["detail"]), {}
        return "Invalid request data.", data
    if isinstance(data, list):
        return "Invalid request data.", {"non_field_errors": [str(item) for item in data]}
    return str(data), {}


def arvo_exception_handler(exc: Exception, context: dict[str, Any]) -> Response:
    request_id = _extract_request_id(context)

    if isinstance(exc, AppError):
        payload = build_error_envelope(
            error_code=exc.error_code,
            message=exc.message,
            field_errors=exc.field_errors,
            request_id=request_id,
        )
        return Response(payload, status=exc.status_code)

    if isinstance(exc, Http404):
        exc = exceptions.NotFound()
    elif isinstance(exc, DjangoPermissionDenied):
        exc = exceptions.PermissionDenied()

    response = drf_exception_handler(exc, context)
    if response is not None:
        message, field_errors = _normalize_detail(response.data)
        error_code = STATUS_ERROR_CODES.get(response.status_code, "request_error")
        if response.status_code == status.HTTP_400_BAD_REQUEST and field_errors:
            message = "Invalid request data."
        payload = build_error_envelope(
            error_code=error_code,
            message=message,
            field_errors=field_errors,
            request_id=request_id,
        )
        return Response(payload, status=response.status_code, headers=response.headers)

    logger.error("Unhandled API exception type=%s request_id=%s", type(exc).__name__, request_id)
    payload = build_error_envelope(
        error_code="internal_error",
        message="An unexpected error occurred.",
        field_errors={},
        request_id=request_id,
    )
    return Response(payload, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
