# models.py - Defines permissions, tenant roles, scoped grants, and append-only audit logs.
from typing import ClassVar

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from common.db.base_models import TenantScopedModel, UUIDTimestampModel


class RoleScopeType(models.TextChoices):
    ORG = "ORG", "Organization"
    BRANCH = "BRANCH", "Branch"
    WAREHOUSE = "WAREHOUSE", "Warehouse"


class Permission(UUIDTimestampModel):
    code = models.CharField(max_length=150, unique=True)
    module_code = models.CharField(max_length=80)
    description = models.TextField(default="", blank=True)

    class Meta:
        db_table = "permissions"

    def __str__(self) -> str:
        return self.code


class Role(TenantScopedModel):
    code = models.CharField(max_length=80)
    name = models.CharField(max_length=120)
    description = models.TextField(default="", blank=True)
    is_system = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "roles"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="roles_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "code"], name="roles_org_code_uniq"),
        ]

    def __str__(self) -> str:
        return self.code


class RolePermission(TenantScopedModel):
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="role_permissions")
    permission = models.ForeignKey(Permission, on_delete=models.PROTECT, related_name="role_links")

    class Meta:
        db_table = "role_permissions"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["organization", "role", "permission"],
                name="role_permissions_org_role_perm_uniq",
            ),
        ]


class UserRole(TenantScopedModel):
    membership = models.ForeignKey(
        "tenancy.Membership",
        on_delete=models.PROTECT,
        related_name="role_grants",
    )
    role = models.ForeignKey(Role, on_delete=models.PROTECT, related_name="user_grants")
    scope_type = models.CharField(max_length=24, choices=RoleScopeType.choices)
    branch = models.ForeignKey(
        "tenancy.Branch",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="role_grants",
    )
    warehouse = models.ForeignKey(
        "tenancy.Warehouse",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="role_grants",
    )
    granted_by = models.ForeignKey(
        "tenancy.Membership",
        on_delete=models.PROTECT,
        related_name="granted_roles",
    )
    granted_at = models.DateTimeField(default=timezone.now)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "user_roles"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="user_roles_org_id_uniq"),
            models.CheckConstraint(
                condition=(
                    (Q(scope_type=RoleScopeType.ORG) & Q(branch__isnull=True) & Q(warehouse__isnull=True))
                    | (
                        Q(scope_type=RoleScopeType.BRANCH)
                        & Q(branch__isnull=False)
                        & Q(warehouse__isnull=True)
                    )
                    | (
                        Q(scope_type=RoleScopeType.WAREHOUSE)
                        & Q(branch__isnull=True)
                        & Q(warehouse__isnull=False)
                    )
                ),
                name="user_roles_valid_scope_shape",
            ),
            models.UniqueConstraint(
                fields=["organization", "membership", "role"],
                condition=Q(scope_type=RoleScopeType.ORG, revoked_at__isnull=True),
                name="user_roles_active_org_uniq",
            ),
            models.UniqueConstraint(
                fields=["organization", "membership", "role", "branch"],
                condition=Q(scope_type=RoleScopeType.BRANCH, revoked_at__isnull=True),
                name="user_roles_active_branch_uniq",
            ),
            models.UniqueConstraint(
                fields=["organization", "membership", "role", "warehouse"],
                condition=Q(scope_type=RoleScopeType.WAREHOUSE, revoked_at__isnull=True),
                name="user_roles_active_warehouse_uniq",
            ),
        ]


class AuditLog(TenantScopedModel):
    actor_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    actor_membership = models.ForeignKey(
        "tenancy.Membership",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    action = models.CharField(max_length=120)
    target_type = models.CharField(max_length=80)
    target_id = models.CharField(max_length=80, default="", blank=True)
    reason = models.CharField(max_length=250, default="", blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    request_id = models.CharField(max_length=64, default="", blank=True)

    class Meta:
        db_table = "audit_logs"
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["organization", "created_at"], name="audit_logs_org_created_idx"),
        ]
