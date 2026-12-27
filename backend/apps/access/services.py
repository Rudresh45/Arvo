# services.py - Evaluates scoped role grants and writes append-only audit log entries.
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from apps.access.models import AuditLog, RoleScopeType


@dataclass(frozen=True)
class GrantSnapshot:
    permission_codes: frozenset[str]
    scope_type: str
    is_active: bool
    branch_id: UUID | None = None
    warehouse_id: UUID | None = None


def has_scoped_permission(
    grants: Iterable[GrantSnapshot],
    permission_code: str,
    *,
    branch_id: UUID | None = None,
    warehouse_id: UUID | None = None,
    warehouse_branch_id: UUID | None = None,
) -> bool:
    for grant in grants:
        if not grant.is_active or permission_code not in grant.permission_codes:
            continue
        if grant.scope_type == RoleScopeType.ORG:
            return True
        if grant.scope_type == RoleScopeType.BRANCH and grant.branch_id is not None:
            if branch_id is not None and grant.branch_id == branch_id:
                return True
            if warehouse_branch_id is not None and grant.branch_id == warehouse_branch_id:
                return True
        if (
            grant.scope_type == RoleScopeType.WAREHOUSE
            and grant.warehouse_id is not None
            and warehouse_id is not None
            and grant.warehouse_id == warehouse_id
        ):
            return True
    return False


def record_audit_event(
    *,
    organization_id: UUID,
    action: str,
    target_type: str,
    target_id: str = "",
    actor_user_id: UUID | None = None,
    actor_membership_id: UUID | None = None,
    reason: str = "",
    metadata: dict[str, Any] | None = None,
    request_id: str = "",
) -> AuditLog:
    return AuditLog.objects.create(
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_membership_id=actor_membership_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        reason=reason,
        metadata=metadata or {},
        request_id=request_id,
    )
