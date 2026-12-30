# api.py - Exposes posting audit reads and policy-gated quick posting command endpoints.
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, serializers
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.posting.models import (
    DurableJob,
    IdempotencyKey,
    OutboxEvent,
    PostingRecord,
    PostingSourceLink,
)
from common.api.errors import ConflictError, ErrorEnvelopeSerializer
from common.api.tenant_views import TenantReadOnlyListView, tenant_request_scope


class PostingRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = PostingRecord
        fields = ("id", "operation", "idempotency", "posting_date", "posted_at", "actor_membership", "correlation_id", "reverses_posting")
        read_only_fields = fields


class PostingSourceLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = PostingSourceLink
        fields = (
            "id",
            "posting",
            "source_action",
            "goods_receipt",
            "delivery",
            "invoice",
            "supplier_bill",
            "payment",
            "payment_allocation",
            "open_item_adjustment",
            "credit_note",
            "purchase_return",
            "sales_return",
            "purchase_debit_note",
            "transfer",
            "stock_count",
            "stock_adjustment",
            "import_batch",
        )
        read_only_fields = fields


class OutboxEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = OutboxEvent
        fields = ("id", "event_type", "schema_version", "aggregate_type", "aggregate_id", "occurred_at", "status", "attempts", "published_at")
        read_only_fields = fields


class DurableJobSerializer(serializers.ModelSerializer):
    class Meta:
        model = DurableJob
        fields = ("id", "job_type", "dedupe_key", "status", "attempts", "max_attempts", "next_run_at", "last_error_code", "completed_at")
        read_only_fields = fields


class IdempotencyKeySerializer(serializers.ModelSerializer):
    class Meta:
        model = IdempotencyKey
        fields = ("id", "operation", "key", "actor_membership", "state", "response_status", "response_reference", "completed_at")
        read_only_fields = fields


class PostingRecordListView(TenantReadOnlyListView):
    model = PostingRecord
    serializer_class = PostingRecordSerializer
    read_permission = "posting.read"


class PostingSourceLinkListView(TenantReadOnlyListView):
    model = PostingSourceLink
    serializer_class = PostingSourceLinkSerializer
    read_permission = "posting.read"


class OutboxEventListView(TenantReadOnlyListView):
    model = OutboxEvent
    serializer_class = OutboxEventSerializer
    read_permission = "posting.outbox.read"


class DurableJobListView(TenantReadOnlyListView):
    model = DurableJob
    serializer_class = DurableJobSerializer
    read_permission = "posting.job.read"


class IdempotencyKeyListView(TenantReadOnlyListView):
    model = IdempotencyKey
    serializer_class = IdempotencyKeySerializer
    read_permission = "posting.idempotency.read"


@method_decorator(csrf_protect, name="dispatch")
class PolicyGatedQuickPostView(APIView):
    permission_classes = (permissions.IsAuthenticated,)
    required_permission = "posting.command"

    @extend_schema(request=None, responses={409: ErrorEnvelopeSerializer})
    def post(self, request: Request) -> Response:
        with tenant_request_scope(request, permission_code=self.required_permission):
            raise ConflictError(
                "Cross-domain posting requires approved M0-003 CA accounting policy and account mappings.",
                error_code="policy_approval_required",
            )
