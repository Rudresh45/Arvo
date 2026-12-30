# tenant_views.py - Provides tenant scope, location RBAC, optimistic locking, IntegrityError mapping, and audit writes.
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from django.db import IntegrityError, connection, transaction
from django.db.models import Q
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import permissions, serializers, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.models import RolePermission, RoleScopeType, UserRole
from apps.access.services import GrantSnapshot, has_scoped_permission, record_audit_event
from apps.tenancy.models import Membership, MembershipStatus, OrganizationStatus, Warehouse
from common.api.errors import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    ValidationAppError,
)
from common.db.tenant_context import set_tenant_context

ACTIVE_ORG_SESSION_KEY = "active_organization_id"
DEFAULT_PAGE_LIMIT = 50
MAX_PAGE_LIMIT = 200


@dataclass(frozen=True)
class TenantContext:
    organization_id: UUID
    membership_id: UUID
    user_id: UUID
    grants: tuple[GrantSnapshot, ...]
    request_id: str = ""


def _load_grants(org_id: UUID, membership_id: UUID) -> tuple[GrantSnapshot, ...]:
    user_roles = (
        UserRole.objects.select_related("role")
        .filter(
            organization_id=org_id,
            membership_id=membership_id,
            revoked_at__isnull=True,
            role__is_active=True,
        )
    )
    role_ids = [ur.role_id for ur in user_roles]
    perms_by_role: dict[UUID, set[str]] = {}
    if role_ids:
        for rp in RolePermission.objects.select_related("permission").filter(
            organization_id=org_id, role_id__in=role_ids
        ):
            perms_by_role.setdefault(rp.role_id, set()).add(rp.permission.code)
    return tuple(
        GrantSnapshot(
            permission_codes=frozenset(perms_by_role.get(ur.role_id, set())),
            scope_type=ur.scope_type,
            is_active=ur.revoked_at is None,
            branch_id=ur.branch_id,
            warehouse_id=ur.warehouse_id,
        )
        for ur in user_roles
    )


def _matching_scope_sets(
    grants: tuple[GrantSnapshot, ...], permission_code: str
) -> tuple[bool, set[UUID], set[UUID]]:
    has_org = False
    branch_ids: set[UUID] = set()
    warehouse_ids: set[UUID] = set()
    for grant in grants:
        if not grant.is_active or permission_code not in grant.permission_codes:
            continue
        if grant.scope_type == RoleScopeType.ORG:
            has_org = True
        elif grant.scope_type == RoleScopeType.BRANCH and grant.branch_id is not None:
            branch_ids.add(grant.branch_id)
        elif grant.scope_type == RoleScopeType.WAREHOUSE and grant.warehouse_id is not None:
            warehouse_ids.add(grant.warehouse_id)
    return has_org, branch_ids, warehouse_ids


def filter_queryset_by_location_grants(
    qs: Any,
    ctx: TenantContext,
    permission_code: str | None,
    *,
    branch_field: str | None = None,
    warehouse_field: str | None = None,
    warehouse_fields: tuple[str, ...] = (),
) -> Any:
    wh_fields = tuple(dict.fromkeys(([warehouse_field] if warehouse_field else []) + list(warehouse_fields)))
    if permission_code is None or (branch_field is None and not wh_fields):
        return qs
    has_org, branch_ids, warehouse_ids = _matching_scope_sets(ctx.grants, permission_code)
    if has_org:
        return qs
    q = Q()
    if branch_field and branch_ids:
        q |= Q(**{f"{branch_field}__in": branch_ids})
    for wf in wh_fields:
        if warehouse_ids:
            q |= Q(**{f"{wf}__in": warehouse_ids})
        if branch_ids and not branch_field:
            q |= Q(
                **{
                    f"{wf}__in": Warehouse.objects.filter(
                        organization_id=ctx.organization_id, branch_id__in=branch_ids
                    ).values_list("id", flat=True)
                }
            )
    if not q:
        return qs.none()
    return qs.filter(q)


def _as_uuid(value: Any) -> UUID | None:
    if value is None or value == "":
        return None
    if isinstance(value, UUID):
        return value
    if hasattr(value, "pk"):
        return _as_uuid(value.pk)
    try:
        return UUID(str(value))
    except ValueError:
        return None


def _resolve_scope_path(source: Any, field_path: str | None, *, allow_id: bool = False) -> UUID | None:
    if not field_path:
        return None
    if field_path == "id":
        return _as_uuid(getattr(source, "pk", None)) if allow_id else None
    parts = field_path.split("__")
    cur = source
    for part in parts[:-1]:
        if cur is None:
            return None
        cur = cur.get(part) if isinstance(cur, dict) else getattr(cur, part, None)
    if cur is None:
        return None
    last = parts[-1]
    if isinstance(cur, dict):
        return _as_uuid(cur.get(last))
    if hasattr(cur, f"{last}_id"):
        return _as_uuid(getattr(cur, f"{last}_id"))
    return _as_uuid(getattr(cur, last, None))


def _warehouse_branch_id(org_id: UUID, warehouse_id: UUID | None) -> UUID | None:
    if warehouse_id is None:
        return None
    return (
        Warehouse.objects.filter(organization_id=org_id, pk=warehouse_id)
        .values_list("branch_id", flat=True)
        .first()
    )


def _assert_scoped_permission(
    ctx: TenantContext,
    permission_code: str | None,
    *,
    branch_id: UUID | None = None,
    warehouse_id: UUID | None = None,
) -> None:
    if permission_code is None:
        return
    wh_branch = _warehouse_branch_id(ctx.organization_id, warehouse_id)
    if not has_scoped_permission(
        ctx.grants,
        permission_code,
        branch_id=branch_id,
        warehouse_id=warehouse_id,
        warehouse_branch_id=wh_branch,
    ):
        raise PermissionDeniedError(
            f"Missing required permission: {permission_code}.",
            error_code="permission_denied",
        )


@contextmanager
def tenant_request_scope(
    request: Request,
    *,
    permission_code: str | None = None,
    branch_id: UUID | None = None,
    warehouse_id: UUID | None = None,
    allow_location_scoped: bool = False,
) -> Generator[TenantContext, None, None]:
    raw_org_id = request.session.get(ACTIVE_ORG_SESSION_KEY)
    if not raw_org_id:
        raise PermissionDeniedError(
            "Active organization context required.",
            error_code="tenant_context_required",
        )
    try:
        org_id = UUID(str(raw_org_id))
    except ValueError as exc:
        raise PermissionDeniedError(
            "Invalid active organization context.",
            error_code="tenant_context_required",
        ) from exc

    with transaction.atomic():
        set_tenant_context(connection, org_id)
        membership = (
            Membership.objects.filter(
                organization_id=org_id,
                user_id=request.user.pk,
                status=MembershipStatus.ACTIVE,
                organization__status__in=(OrganizationStatus.TRIAL, OrganizationStatus.ACTIVE),
            )
            .only("id")
            .first()
        )
        if membership is None:
            raise PermissionDeniedError(
                "Active membership required for active organization.",
                error_code="tenant_context_required",
            )
        grants = _load_grants(org_id, membership.id)
        ctx = TenantContext(
            organization_id=org_id,
            membership_id=membership.id,
            user_id=request.user.pk,
            grants=grants,
            request_id=str(getattr(request, "request_id", "")),
        )
        if permission_code is not None:
            if allow_location_scoped and branch_id is None and warehouse_id is None:
                has_org, branch_ids, warehouse_ids = _matching_scope_sets(grants, permission_code)
                if not (has_org or branch_ids or warehouse_ids):
                    raise PermissionDeniedError(
                        f"Missing required permission: {permission_code}.",
                        error_code="permission_denied",
                    )
            else:
                _assert_scoped_permission(
                    ctx,
                    permission_code,
                    branch_id=branch_id,
                    warehouse_id=warehouse_id,
                )
        yield ctx


def parse_limit_offset(request: Request) -> tuple[int, int]:
    raw_limit = request.query_params.get("limit", str(DEFAULT_PAGE_LIMIT))
    raw_offset = request.query_params.get("offset", "0")
    try:
        limit = int(raw_limit)
        offset = int(raw_offset)
    except ValueError as exc:
        raise ValidationAppError("Pagination limit and offset must be integers.") from exc
    if limit < 1 or limit > MAX_PAGE_LIMIT or offset < 0:
        raise ValidationAppError(f"limit must be 1..{MAX_PAGE_LIMIT} and offset must be >= 0.")
    return limit, offset


def bounded_list_response(
    request: Request,
    queryset: Any,
    serializer_class: type[serializers.Serializer],
) -> Response:
    limit, offset = parse_limit_offset(request)
    rows = list(queryset[offset : offset + limit + 1])
    has_more = len(rows) > limit
    page = rows[:limit]
    return Response(
        {
            "results": serializer_class(page, many=True).data,
            "limit": limit,
            "offset": offset,
            "has_more": has_more,
        },
        status=status.HTTP_200_OK,
    )


def _handle_integrity_error(exc: IntegrityError) -> None:
    raise ConflictError(
        "Operation conflicts with existing records or database constraints.",
        error_code="constraint_violation",
    ) from exc


class TenantReadOnlyListView(APIView):
    permission_classes = (permissions.IsAuthenticated,)
    model: Any = None
    serializer_class: type[serializers.Serializer]
    read_permission: str | None = None
    ordering: tuple[str, ...] = ("-created_at", "id")
    scope_branch_field: str | None = None
    scope_warehouse_field: str | None = None
    scope_warehouse_fields: tuple[str, ...] = ()

    def get_queryset(self, ctx: TenantContext) -> Any:
        qs = self.model.objects.filter(organization_id=ctx.organization_id).order_by(*self.ordering)
        return filter_queryset_by_location_grants(
            qs,
            ctx,
            self.read_permission,
            branch_field=self.scope_branch_field,
            warehouse_field=self.scope_warehouse_field,
            warehouse_fields=self.scope_warehouse_fields,
        )

    def get(self, request: Request) -> Response:
        allow_loc = bool(self.scope_branch_field or self.scope_warehouse_field or self.scope_warehouse_fields)
        with tenant_request_scope(
            request, permission_code=self.read_permission, allow_location_scoped=allow_loc
        ) as ctx:
            return bounded_list_response(request, self.get_queryset(ctx), self.serializer_class)


@method_decorator(csrf_protect, name="dispatch")
class TenantListCreateView(TenantReadOnlyListView):
    write_permission: str | None = None

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id)

    def _extract_scope_targets(
        self, validated_data: dict[str, Any]
    ) -> tuple[UUID | None, list[UUID]]:
        branch_id = _resolve_scope_path(validated_data, self.scope_branch_field)
        wh_paths = tuple(
            dict.fromkeys(
                ([self.scope_warehouse_field] if self.scope_warehouse_field else [])
                + list(self.scope_warehouse_fields)
            )
        )
        warehouse_ids = [
            wh_id
            for wh_id in (_resolve_scope_path(validated_data, path) for path in wh_paths)
            if wh_id is not None
        ]
        return branch_id, warehouse_ids

    def post(self, request: Request) -> Response:
        allow_loc = bool(
            (self.scope_branch_field and self.scope_branch_field != "id")
            or (self.scope_warehouse_field and self.scope_warehouse_field != "id")
            or self.scope_warehouse_fields
        )
        with tenant_request_scope(
            request, permission_code=self.write_permission, allow_location_scoped=allow_loc
        ) as ctx:
            serializer = self.serializer_class(data=request.data)
            serializer.is_valid(raise_exception=True)
            if allow_loc:
                branch_id, warehouse_ids = self._extract_scope_targets(serializer.validated_data)
                if warehouse_ids:
                    for wh_id in warehouse_ids:
                        _assert_scoped_permission(
                            ctx, self.write_permission, branch_id=branch_id, warehouse_id=wh_id
                        )
                else:
                    _assert_scoped_permission(ctx, self.write_permission, branch_id=branch_id)
            try:
                instance = self.perform_create(serializer, ctx)
            except IntegrityError as exc:
                _handle_integrity_error(exc)
            record_audit_event(
                organization_id=ctx.organization_id,
                actor_user_id=ctx.user_id,
                actor_membership_id=ctx.membership_id,
                action=f"{self.model._meta.db_table}.created",
                target_type=self.model._meta.db_table,
                target_id=str(instance.pk),
                request_id=ctx.request_id,
            )
            return Response(self.serializer_class(instance).data, status=status.HTTP_201_CREATED)


@method_decorator(csrf_protect, name="dispatch")
class TenantDetailView(APIView):
    permission_classes = (permissions.IsAuthenticated,)
    model: Any = None
    serializer_class: type[serializers.Serializer]
    read_permission: str | None = None
    write_permission: str | None = None
    allow_update: bool = True
    editable_statuses: tuple[str, ...] | None = None
    scope_branch_field: str | None = None
    scope_warehouse_field: str | None = None
    scope_warehouse_fields: tuple[str, ...] = ()

    def get_object(self, ctx: TenantContext, pk: UUID, *, for_update: bool = False) -> Any:
        qs = self.model.objects.filter(organization_id=ctx.organization_id, pk=pk)
        if for_update:
            qs = qs.select_for_update()
        obj = qs.first()
        if obj is None:
            raise NotFoundError()
        return obj

    def _object_scope_targets(self, obj: Any) -> tuple[UUID | None, list[UUID]]:
        branch_id = _resolve_scope_path(obj, self.scope_branch_field, allow_id=True)
        wh_paths = tuple(
            dict.fromkeys(
                ([self.scope_warehouse_field] if self.scope_warehouse_field else [])
                + list(self.scope_warehouse_fields)
            )
        )
        warehouse_ids = [
            wh_id
            for wh_id in (_resolve_scope_path(obj, path, allow_id=True) for path in wh_paths)
            if wh_id is not None
        ]
        return branch_id, warehouse_ids

    def _assert_object_scope(
        self, ctx: TenantContext, permission_code: str | None, obj: Any, *, require_all_warehouses: bool
    ) -> None:
        branch_id, warehouse_ids = self._object_scope_targets(obj)
        if not warehouse_ids:
            _assert_scoped_permission(ctx, permission_code, branch_id=branch_id)
            return
        if require_all_warehouses:
            for wh_id in warehouse_ids:
                _assert_scoped_permission(ctx, permission_code, branch_id=branch_id, warehouse_id=wh_id)
            return
        for wh_id in warehouse_ids:
            try:
                _assert_scoped_permission(ctx, permission_code, branch_id=branch_id, warehouse_id=wh_id)
                return
            except PermissionDeniedError:
                continue
        raise PermissionDeniedError(
            f"Missing required permission: {permission_code}.",
            error_code="permission_denied",
        )

    def get(self, request: Request, pk: UUID) -> Response:
        allow_loc = bool(self.scope_branch_field or self.scope_warehouse_field or self.scope_warehouse_fields)
        with tenant_request_scope(
            request, permission_code=self.read_permission, allow_location_scoped=allow_loc
        ) as ctx:
            obj = self.get_object(ctx, pk)
            if allow_loc:
                self._assert_object_scope(ctx, self.read_permission, obj, require_all_warehouses=False)
            return Response(self.serializer_class(obj).data, status=status.HTTP_200_OK)

    def patch(self, request: Request, pk: UUID) -> Response:
        if not self.allow_update:
            raise PermissionDeniedError("Updates are not allowed on this resource.")
        allow_loc = bool(self.scope_branch_field or self.scope_warehouse_field or self.scope_warehouse_fields)
        with tenant_request_scope(
            request, permission_code=self.write_permission, allow_location_scoped=allow_loc
        ) as ctx:
            obj = self.get_object(ctx, pk, for_update=True)
            if allow_loc:
                self._assert_object_scope(ctx, self.write_permission, obj, require_all_warehouses=True)
            if self.editable_statuses is not None and getattr(obj, "status", None) not in self.editable_statuses:
                raise ConflictError(
                    f"Record cannot be edited in status {getattr(obj, 'status', '')}.",
                    error_code="invalid_document_state",
                )
            has_version = hasattr(obj, "version")
            if has_version:
                if "version" not in request.data or request.data.get("version") in (None, ""):
                    raise ValidationAppError(
                        "version is required for updates.",
                        field_errors={"version": ["This field is required."]},
                    )
                try:
                    expected_version = int(request.data["version"])
                except (TypeError, ValueError) as exc:
                    raise ValidationAppError("version must be an integer.") from exc
                if obj.version != expected_version:
                    raise ConflictError(
                        "Record was modified by another request; reload and retry.",
                        error_code="stale_version",
                    )
            serializer = self.serializer_class(obj, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            if allow_loc:
                new_branch = _resolve_scope_path(serializer.validated_data, self.scope_branch_field)
                wh_paths = tuple(
                    dict.fromkeys(
                        ([self.scope_warehouse_field] if self.scope_warehouse_field else [])
                        + list(self.scope_warehouse_fields)
                    )
                )
                new_whs = [
                    wh_id
                    for wh_id in (_resolve_scope_path(serializer.validated_data, p) for p in wh_paths)
                    if wh_id is not None
                ]
                if new_branch is not None or new_whs:
                    cur_branch, cur_whs = self._object_scope_targets(obj)
                    target_branch = new_branch if new_branch is not None else cur_branch
                    target_whs = new_whs or cur_whs
                    if target_whs:
                        for wh_id in target_whs:
                            _assert_scoped_permission(
                                ctx, self.write_permission, branch_id=target_branch, warehouse_id=wh_id
                            )
                    else:
                        _assert_scoped_permission(ctx, self.write_permission, branch_id=target_branch)
            try:
                if has_version:
                    serializer.save(version=obj.version + 1)
                else:
                    serializer.save()
            except IntegrityError as exc:
                _handle_integrity_error(exc)
            record_audit_event(
                organization_id=ctx.organization_id,
                actor_user_id=ctx.user_id,
                actor_membership_id=ctx.membership_id,
                action=f"{self.model._meta.db_table}.updated",
                target_type=self.model._meta.db_table,
                target_id=str(obj.pk),
                metadata={"fields": sorted(serializer.validated_data.keys())},
                request_id=ctx.request_id,
            )
            return Response(serializer.data, status=status.HTTP_200_OK)
