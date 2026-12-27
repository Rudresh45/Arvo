# middleware.py - Assigns validated UUID request IDs to every HTTP request.
from collections.abc import Callable
from uuid import UUID, uuid4

from django.http import HttpRequest, HttpResponse

REQUEST_ID_HEADER = "X-Request-ID"


def _resolve_request_id(raw_value: str | None) -> str:
    if raw_value and len(raw_value) <= 64:
        try:
            return str(UUID(raw_value))
        except ValueError:
            pass
    return str(uuid4())


class RequestIDMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        request_id = _resolve_request_id(request.headers.get(REQUEST_ID_HEADER))
        request.request_id = request_id
        response = self.get_response(request)
        response[REQUEST_ID_HEADER] = request_id
        return response
