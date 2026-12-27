# models.py - Defines allowlisted workflow profiles, approval requests, and immutable decisions.
from typing import ClassVar

from django.db import models
from django.utils import timezone

from common.db.base_models import TenantScopedModel


class WorkflowDefinition(TenantScopedModel):
    configuration = models.ForeignKey(
        "configuration.ConfigurationVersion", on_delete=models.PROTECT, related_name="workflows"
    )
    code = models.CharField(max_length=80)
    entity_type = models.CharField(max_length=40)
    profile_code = models.CharField(max_length=60)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "workflow_definitions"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="wf_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "configuration", "code"], name="wf_cfg_code_uniq"),
        ]


class WorkflowState(TenantScopedModel):
    workflow = models.ForeignKey(WorkflowDefinition, on_delete=models.PROTECT, related_name="states")
    state_code = models.CharField(max_length=32)
    label = models.CharField(max_length=80)
    is_terminal = models.BooleanField(default=False)
    is_initial = models.BooleanField(default=False)

    class Meta:
        db_table = "workflow_states"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="wfs_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "workflow", "state_code"], name="wfs_uniq"),
        ]


class WorkflowTransition(TenantScopedModel):
    workflow = models.ForeignKey(WorkflowDefinition, on_delete=models.PROTECT, related_name="transitions")
    from_state = models.ForeignKey(
        WorkflowState, on_delete=models.PROTECT, related_name="outgoing_transitions"
    )
    to_state = models.ForeignKey(
        WorkflowState, on_delete=models.PROTECT, related_name="incoming_transitions"
    )
    action_code = models.CharField(max_length=80)
    required_permission = models.ForeignKey(
        "access.Permission", on_delete=models.PROTECT, related_name="workflow_transitions"
    )
    criteria = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "workflow_transitions"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["organization", "workflow", "from_state", "action_code"],
                name="wft_uniq",
            ),
        ]


class ApprovalRequest(TenantScopedModel):
    workflow = models.ForeignKey(WorkflowDefinition, on_delete=models.PROTECT, related_name="requests")
    purchase_order = models.ForeignKey(
        "procurement.PurchaseOrder",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="approval_requests",
    )
    sales_order = models.ForeignKey(
        "sales.SalesOrder",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="approval_requests",
    )
    stock_adjustment = models.ForeignKey(
        "inventory.StockAdjustment",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="approval_requests",
    )
    stock_transfer = models.ForeignKey(
        "inventory.StockTransfer",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="approval_requests",
    )
    requested_by = models.ForeignKey(
        "tenancy.Membership", on_delete=models.PROTECT, related_name="approval_requests"
    )
    state = models.CharField(max_length=24, default="PENDING")
    record_version = models.PositiveBigIntegerField()
    reason = models.TextField(default="", blank=True)

    class Meta:
        db_table = "approval_requests"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="apreq_org_id_uniq"),
        ]


class ApprovalDecision(TenantScopedModel):
    approval_request = models.ForeignKey(
        ApprovalRequest, on_delete=models.PROTECT, related_name="decisions"
    )
    decided_by = models.ForeignKey(
        "tenancy.Membership", on_delete=models.PROTECT, related_name="approval_decisions"
    )
    step_no = models.PositiveIntegerField()
    action = models.CharField(max_length=24)
    reason = models.TextField(default="", blank=True)
    decided_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "approval_decisions"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["organization", "approval_request", "step_no"],
                name="apdec_step_uniq",
            ),
        ]
