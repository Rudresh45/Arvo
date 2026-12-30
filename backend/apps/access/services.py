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
    need_branch = branch_id is not None
    need_wh = warehouse_id is not None
    branch_ok = not need_branch
    wh_ok = not need_wh
    for grant in grants:
        if not grant.is_active or permission_code not in grant.permission_codes:
            continue
        if grant.scope_type == RoleScopeType.ORG:
            return True
        if grant.scope_type == RoleScopeType.BRANCH and grant.branch_id is not None:
            if need_branch and grant.branch_id == branch_id:
                branch_ok = True
            if need_wh and warehouse_branch_id is not None and grant.branch_id == warehouse_branch_id:
                wh_ok = True
            if branch_ok and wh_ok:
                return True
        if (
            grant.scope_type == RoleScopeType.WAREHOUSE
            and grant.warehouse_id is not None
            and need_wh
            and grant.warehouse_id == warehouse_id
            and (not need_branch or (warehouse_branch_id is not None and warehouse_branch_id == branch_id))
        ):
            return True
    return (need_branch or need_wh) and branch_ok and wh_ok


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
