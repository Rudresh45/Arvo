# api.py - Implements CSRF-protected cookie session login, logout, context, and tenant switch APIs.
from typing import Any
from uuid import UUID

from django.contrib.auth import get_user_model, login, logout
from django.db import connection, transaction
from django.middleware.csrf import get_token
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import permissions, serializers, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.access.models import AuditLog, Role, RolePermission, UserRole
from apps.access.services import record_audit_event
from apps.identity.models import normalize_identity_email
from apps.tenancy.models import Membership, MembershipStatus, Organization
from apps.tenancy.services import normalize_staff_username
from common.api.errors import ConflictError, NotFoundError, PermissionDeniedError, UnauthorizedError
from common.api.tenant_views import (
    TenantContext,
    TenantListCreateView,
    TenantReadOnlyListView,
    tenant_request_scope,
)
from common.db.tenant_context import set_tenant_context

ACTIVE_ORG_SESSION_KEY = "active_organization_id"
INVALID_CREDENTIALS_MSG = "Invalid credentials."


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(required=False, allow_blank=False)
    organization_slug = serializers.SlugField(required=False, allow_blank=False)
    staff_username = serializers.CharField(max_length=80, required=False, allow_blank=False)
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        has_email = bool(attrs.get("email"))
        has_staff = bool(attrs.get("organization_slug") or attrs.get("staff_username"))
        if has_email == has_staff:
            raise serializers.ValidationError(
                "Provide either email or organization_slug with staff_username."
            )
        if has_staff and not (attrs.get("organization_slug") and attrs.get("staff_username")):
            raise serializers.ValidationError(
                "Both organization_slug and staff_username are required for staff login."
            )
        return attrs


class SwitchOrganizationSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()


def _has_active_membership(user_id: UUID, org_id: UUID) -> bool:
    with transaction.atomic():
        set_tenant_context(connection, org_id)
        return Membership.objects.filter(
            organization_id=org_id,
            user_id=user_id,
            status=MembershipStatus.ACTIVE,
        ).exists()


def _authenticate_dual_mode(data: dict[str, Any]) -> tuple[Any, UUID | None]:
    user_model = get_user_model()
    password = data["password"]
    if "email" in data:
        normalized_email = normalize_identity_email(data["email"])
        if not normalized_email:
            return None, None
        user = user_model.objects.filter(email_normalized=normalized_email).first()
        if user is None or not user.is_active or not user.check_password(password):
            return None, None
        return user, None

    org = Organization.objects.filter(slug=data["organization_slug"].strip().lower()).first()
    staff_username = normalize_staff_username(data["staff_username"])
    if org is None or not staff_username:
        return None, None
    with transaction.atomic():
        set_tenant_context(connection, org.id)
        membership = (
            Membership.objects.select_related("user")
            .filter(
                organization_id=org.id,
                staff_username=staff_username,
                status=MembershipStatus.ACTIVE,
            )
            .first()
        )
    if membership is None:
        return None, None
    user = membership.user
    if not user.is_active or not user.check_password(password):
        return None, None
    return user, org.id


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfTokenView(APIView):
    permission_classes = (permissions.AllowAny,)
    authentication_classes = ()

    def get(self, request: Request) -> Response:
        return Response({"csrf_token": get_token(request._request)}, status=status.HTTP_200_OK)


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    permission_classes = (permissions.AllowAny,)
    authentication_classes = ()
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "login"

    def post(self, request: Request) -> Response:
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user, active_org_id = _authenticate_dual_mode(serializer.validated_data)
        if user is None:
            raise UnauthorizedError(INVALID_CREDENTIALS_MSG)
        login(request._request, user, backend="django.contrib.auth.backends.ModelBackend")
        if active_org_id is not None:
            request.session[ACTIVE_ORG_SESSION_KEY] = str(active_org_id)
        else:
            request.session.pop(ACTIVE_ORG_SESSION_KEY, None)
        return Response(
            {
                "user_id": str(user.pk),
                "display_name": user.display_name,
                "active_organization_id": str(active_org_id) if active_org_id else None,
            },
            status=status.HTTP_200_OK,
        )


@method_decorator(csrf_protect, name="dispatch")
class LogoutView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request: Request) -> Response:
        logout(request._request)
        return Response({"status": "logged_out"}, status=status.HTTP_200_OK)


class MeView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request: Request) -> Response:
        user = request.user
        raw_org_id = request.session.get(ACTIVE_ORG_SESSION_KEY)
        active_org_id: str | None = None
        if raw_org_id is not None:
            try:
                parsed_org_id = UUID(str(raw_org_id))
            except ValueError:
                parsed_org_id = None
            if parsed_org_id is not None and _has_active_membership(user.pk, parsed_org_id):
                active_org_id = str(parsed_org_id)
            else:
                request.session.pop(ACTIVE_ORG_SESSION_KEY, None)
        return Response(
            {
                "user_id": str(user.pk),
                "display_name": user.display_name,
                "email": user.email_normalized,
                "active_organization_id": active_org_id,
            },
            status=status.HTTP_200_OK,
        )


@method_decorator(csrf_protect, name="dispatch")
class SwitchOrganizationView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request: Request) -> Response:
        serializer = SwitchOrganizationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        org_id: UUID = serializer.validated_data["organization_id"]
        if not _has_active_membership(request.user.pk, org_id):
            raise PermissionDeniedError("Active membership required for requested organization.")
        request.session[ACTIVE_ORG_SESSION_KEY] = str(org_id)
        with transaction.atomic():
            set_tenant_context(connection, org_id)
            record_audit_event(
                organization_id=org_id,
                actor_user_id=request.user.pk,
                action="auth.switch_organization",
                target_type="organizations",
                target_id=str(org_id),
                request_id=str(getattr(request, "request_id", "")),
            )
        return Response({"active_organization_id": str(org_id)}, status=status.HTTP_200_OK)


class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ("id", "code", "name", "description", "is_system", "is_active")
        read_only_fields = ("id", "is_system")


class RolePermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = RolePermission
        fields = ("id", "role", "permission")
        read_only_fields = ("id",)


class UserRoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserRole
        fields = ("id", "membership", "role", "scope_type", "branch", "warehouse", "granted_by", "granted_at", "revoked_at")
        read_only_fields = ("id", "granted_by", "granted_at", "revoked_at")


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = ("id", "actor_user", "actor_membership", "action", "target_type", "target_id", "reason", "metadata", "request_id", "created_at")
        read_only_fields = fields


class RoleListCreateView(TenantListCreateView):
    model = Role
    serializer_class = RoleSerializer
    read_permission = "access.role.read"
    write_permission = "access.role.manage"
    ordering = ("code", "id")


class RolePermissionListCreateView(TenantListCreateView):
    model = RolePermission
    serializer_class = RolePermissionSerializer
    read_permission = "access.role.read"
    write_permission = "access.role.manage"


class UserRoleListCreateView(TenantListCreateView):
    model = UserRole
    serializer_class = UserRoleSerializer
    read_permission = "access.grant.read"
    write_permission = "access.grant.manage"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, granted_by_id=ctx.membership_id)


class AuditLogListView(TenantReadOnlyListView):
    model = AuditLog
    serializer_class = AuditLogSerializer
    read_permission = "access.audit.read"


@method_decorator(csrf_protect, name="dispatch")
class RevokeUserRoleView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request: Request, pk: UUID) -> Response:
        with tenant_request_scope(request, permission_code="access.grant.manage") as ctx:
            grant = (
                UserRole.objects.select_for_update()
                .filter(organization_id=ctx.organization_id, pk=pk)
                .first()
            )
            if grant is None:
                raise NotFoundError()
            if grant.revoked_at is not None:
                raise ConflictError("Role grant is already revoked.")
            grant.revoked_at = timezone.now()
            grant.save(update_fields=["revoked_at", "updated_at"])
            record_audit_event(
                organization_id=ctx.organization_id,
                actor_user_id=ctx.user_id,
                actor_membership_id=ctx.membership_id,
                action="user_roles.revoked",
                target_type="user_roles",
                target_id=str(grant.pk),
                request_id=ctx.request_id,
            )
            return Response(UserRoleSerializer(grant).data, status=status.HTTP_200_OK)
