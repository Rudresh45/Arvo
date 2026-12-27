# api.py - Implements CSRF-protected cookie session login, logout, context, and tenant switch APIs.
from typing import Any
from uuid import UUID

from django.contrib.auth import get_user_model, login, logout
from django.db import connection, transaction
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import permissions, serializers, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.identity.models import normalize_identity_email
from apps.tenancy.models import Membership, MembershipStatus, Organization
from apps.tenancy.services import normalize_staff_username
from common.api.errors import PermissionDeniedError, UnauthorizedError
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


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    permission_classes = (permissions.AllowAny,)
    authentication_classes = ()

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
        return Response(
            {
                "user_id": str(user.pk),
                "display_name": user.display_name,
                "email": user.email_normalized,
                "active_organization_id": raw_org_id,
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
        with transaction.atomic():
            set_tenant_context(connection, org_id)
            has_membership = Membership.objects.filter(
                organization_id=org_id,
                user_id=request.user.pk,
                status=MembershipStatus.ACTIVE,
            ).exists()
        if not has_membership:
            raise PermissionDeniedError("Active membership required for requested organization.")
        request.session[ACTIVE_ORG_SESSION_KEY] = str(org_id)
        return Response({"active_organization_id": str(org_id)}, status=status.HTTP_200_OK)
