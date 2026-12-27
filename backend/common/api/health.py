# health.py - Provides liveness and PostgreSQL readiness endpoints for operational checks.
import logging

from django.db import DatabaseError, connection
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, serializers, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from common.api.errors import ServiceUnavailableError

logger = logging.getLogger(__name__)


class HealthStatusSerializer(serializers.Serializer):
    status = serializers.CharField()


class ErrorEnvelopeSerializer(serializers.Serializer):
    error_code = serializers.CharField()
    message = serializers.CharField()
    field_errors = serializers.DictField(child=serializers.JSONField())
    request_id = serializers.CharField()


class HealthView(APIView):
    permission_classes = (permissions.AllowAny,)
    authentication_classes = ()

    @extend_schema(responses={200: HealthStatusSerializer})
    def get(self, request: Request) -> Response:
        return Response({"status": "ok"}, status=status.HTTP_200_OK)


class ReadinessView(APIView):
    permission_classes = (permissions.AllowAny,)
    authentication_classes = ()

    @extend_schema(
        responses={
            200: HealthStatusSerializer,
            503: ErrorEnvelopeSerializer,
        }
    )
    def get(self, request: Request) -> Response:
        try:
            with connection.cursor() as cur:
                cur.execute("SELECT 1")
                cur.fetchone()
        except DatabaseError as exc:
            logger.warning("Readiness database check failed type=%s", type(exc).__name__)
            raise ServiceUnavailableError("Database is unavailable.") from None
        return Response({"status": "ready"}, status=status.HTTP_200_OK)
