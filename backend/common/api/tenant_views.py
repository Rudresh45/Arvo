# tenant_views.py - Provides shared tenant context resolution, RBAC checks, and bounded DRF list/detail views.
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from django.db import connection, transaction
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import permissions, serializers, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.models import RolePermission, UserRole
from apps.access.services import GrantSnapshot, has_scoped_permission
from apps.tenancy.models import Membership, MembershipStatus
from common.api.errors import NotFoundError, PermissionDeniedError, ValidationAppError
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


@contextmanager
def tenant_request_scope(
    request: Request,
    *,
    permission_code: str | None = None,
    branch_id: UUID | None = None,
    warehouse_id: UUID | None = None,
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
        if permission_code is not None and not has_scoped_permission(
            grants,
            permission_code,
            branch_id=branch_id,
            warehouse_id=warehouse_id,
        ):
            raise PermissionDeniedError(
                f"Missing required permission: {permission_code}.",
                error_code="permission_denied",
            )
        yield TenantContext(
            organization_id=org_id,
            membership_id=membership.id,
            user_id=request.user.pk,
            grants=grants,
        )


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


class TenantReadOnlyListView(APIView):
    permission_classes = (permissions.IsAuthenticated,)
    model: Any = None
    serializer_class: type[serializers.Serializer]
    read_permission: str | None = None
    ordering: tuple[str, ...] = ("-created_at", "id")

    def get_queryset(self, ctx: TenantContext) -> Any:
        return self.model.objects.filter(organization_id=ctx.organization_id).order_by(*self.ordering)

    def get(self, request: Request) -> Response:
        with tenant_request_scope(request, permission_code=self.read_permission) as ctx:
            return bounded_list_response(request, self.get_queryset(ctx), self.serializer_class)


@method_decorator(csrf_protect, name="dispatch")
class TenantListCreateView(TenantReadOnlyListView):
    write_permission: str | None = None

    def perform_create(
        self,
        serializer: serializers.Serializer,
        ctx: TenantContext,
    ) -> Any:
        return serializer.save(organization_id=ctx.organization_id)

    def post(self, request: Request) -> Response:
        with tenant_request_scope(request, permission_code=self.write_permission) as ctx:
            serializer = self.serializer_class(data=request.data)
            serializer.is_valid(raise_exception=True)
            instance = self.perform_create(serializer, ctx)
            return Response(self.serializer_class(instance).data, status=status.HTTP_201_CREATED)


@method_decorator(csrf_protect, name="dispatch")
class TenantDetailView(APIView):
    permission_classes = (permissions.IsAuthenticated,)
    model: Any = None
    serializer_class: type[serializers.Serializer]
    read_permission: str | None = None
    write_permission: str | None = None
    allow_update: bool = True

    def get_object(self, ctx: TenantContext, pk: UUID) -> Any:
        obj = self.model.objects.filter(organization_id=ctx.organization_id, pk=pk).first()
        if obj is None:
            raise NotFoundError()
        return obj

    def get(self, request: Request, pk: UUID) -> Response:
        with tenant_request_scope(request, permission_code=self.read_permission) as ctx:
            return Response(self.serializer_class(self.get_object(ctx, pk)).data, status=status.HTTP_200_OK)

    def patch(self, request: Request, pk: UUID) -> Response:
        if not self.allow_update:
            raise PermissionDeniedError("Updates are not allowed on this resource.")
        with tenant_request_scope(request, permission_code=self.write_permission) as ctx:
            obj = self.get_object(ctx, pk)
            serializer = self.serializer_class(obj, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
