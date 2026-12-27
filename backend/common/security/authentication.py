# authentication.py - Enforces CSRF failures using the standard ADR-0001 csrf_failed error code.
from rest_framework import exceptions
from rest_framework.authentication import SessionAuthentication
from rest_framework.request import Request

from common.api.errors import PermissionDeniedError


class CsrfEnforcingSessionAuthentication(SessionAuthentication):
    def enforce_csrf(self, request: Request) -> None:
        try:
            super().enforce_csrf(request)
        except exceptions.PermissionDenied:
            raise PermissionDeniedError(
                "CSRF verification failed.",
                error_code="csrf_failed",
            ) from None
