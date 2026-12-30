# authentication.py - Enforces CSRF failures and registers the OpenAPI session authentication scheme.
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework import exceptions
from rest_framework.authentication import SessionAuthentication
from rest_framework.request import Request

from common.api.errors import PermissionDeniedError


class CsrfEnforcingSessionAuthentication(SessionAuthentication):
    def authenticate_header(self, request: Request) -> str:
        return 'Session realm="api"'

    def enforce_csrf(self, request: Request) -> None:
        try:
            super().enforce_csrf(request)
        except exceptions.PermissionDenied:
            raise PermissionDeniedError(
                "CSRF verification failed.",
                error_code="csrf_failed",
            ) from None


class CsrfEnforcingSessionAuthScheme(OpenApiAuthenticationExtension):
    target_class = "common.security.authentication.CsrfEnforcingSessionAuthentication"
    name = "cookieSession"

    def get_security_definition(self, auto_schema: object) -> dict[str, object]:
        return {
            "type": "apiKey",
            "in": "cookie",
            "name": "sessionid",
        }
