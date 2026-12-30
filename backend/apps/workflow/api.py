# api.py - Exposes workflow definitions and approval requests with separation-of-duties decision checks.
from typing import Any
from uuid import UUID

from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, serializers, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.services import record_audit_event
from apps.workflow.models import ApprovalDecision, ApprovalRequest, WorkflowDefinition
from common.api.errors import (
    ConflictError,
    ErrorEnvelopeSerializer,
    NotFoundError,
    PermissionDeniedError,
)
from common.api.tenant_views import TenantContext, TenantListCreateView, tenant_request_scope


class WorkflowDefinitionSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkflowDefinition
        fields = ("id", "configuration", "code", "entity_type", "profile_code", "is_active")
        read_only_fields = ("id",)


class ApprovalRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApprovalRequest
        fields = (
            "id",
            "workflow",
            "purchase_order",
            "sales_order",
            "stock_adjustment",
            "stock_transfer",
            "requested_by",
            "state",
            "record_version",
            "reason",
            "created_at",
        )
        read_only_fields = ("id", "requested_by", "state", "created_at")


class ApprovalDecisionInputSerializer(serializers.Serializer):
    step_no = serializers.IntegerField(min_value=1)
    action = serializers.ChoiceField(choices=("APPROVE", "REJECT"))
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class ApprovalDecisionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApprovalDecision
        fields = ("id", "approval_request", "decided_by", "step_no", "action", "reason", "decided_at")
        read_only_fields = fields


class WorkflowDefinitionListCreateView(TenantListCreateView):
    model = WorkflowDefinition
    serializer_class = WorkflowDefinitionSerializer
    read_permission = "workflow.read"
    write_permission = "workflow.manage"


class ApprovalRequestListCreateView(TenantListCreateView):
    model = ApprovalRequest
    serializer_class = ApprovalRequestSerializer
    read_permission = "workflow.approval.read"
    write_permission = "workflow.approval.request"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, requested_by_id=ctx.membership_id)


@method_decorator(csrf_protect, name="dispatch")
class DecideApprovalRequestView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @extend_schema(
        request=ApprovalDecisionInputSerializer,
        responses={
            201: ApprovalDecisionSerializer,
            403: ErrorEnvelopeSerializer,
            409: ErrorEnvelopeSerializer,
        },
    )
    def post(self, request: Request, pk: UUID) -> Response:
        with tenant_request_scope(request, permission_code="workflow.approval.decide") as ctx:
            serializer = ApprovalDecisionInputSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            data = serializer.validated_data
            apreq = (
                ApprovalRequest.objects.select_for_update()
                .filter(organization_id=ctx.organization_id, pk=pk)
                .first()
            )
            if apreq is None:
                raise NotFoundError()
            if apreq.state != "PENDING":
                raise ConflictError(f"Approval request is already {apreq.state}.")
            if apreq.requested_by_id == ctx.membership_id:
                raise PermissionDeniedError(
                    "Requester cannot approve or reject their own approval request.",
                    error_code="separation_of_duties_violation",
                )
            decision = ApprovalDecision.objects.create(
                organization_id=ctx.organization_id,
                approval_request_id=apreq.id,
                decided_by_id=ctx.membership_id,
                step_no=data["step_no"],
                action=data["action"],
                reason=data["reason"],
            )
            apreq.state = "APPROVED" if data["action"] == "APPROVE" else "REJECTED"
            apreq.save(update_fields=["state", "updated_at"])
            record_audit_event(
                organization_id=ctx.organization_id,
                actor_user_id=ctx.user_id,
                actor_membership_id=ctx.membership_id,
                action=f"approval_requests.{data['action'].lower()}",
                target_type="approval_requests",
                target_id=str(apreq.pk),
                reason=data["reason"],
                request_id=ctx.request_id,
            )
            return Response(ApprovalDecisionSerializer(decision).data, status=status.HTTP_201_CREATED)
