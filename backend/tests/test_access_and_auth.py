# test_access_and_auth.py - Verifies RBAC scoping, dual-mode login non-enumeration, CSRF, and org switching.
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from django.db import models
from django.test import override_settings
from rest_framework import exceptions
from rest_framework.test import APIClient, APIRequestFactory, force_authenticate

from apps.access.api import (
    INVALID_CREDENTIALS_MSG,
    LoginSerializer,
    LoginView,
    MeView,
    MyOrganizationsView,
    SwitchOrganizationView,
    _authenticate_dual_mode,
)
from apps.access.models import Role, RolePermission, RoleScopeType, UserRole
from apps.access.services import GrantSnapshot, has_scoped_permission
from apps.identity.models import User
from apps.tenancy.models import OrganizationStatus
from apps.tenancy.selectors import UserMembershipSummary
from common.api.errors import PermissionDeniedError
from common.api.tenant_views import ACTIVE_ORG_SESSION_KEY
from common.security.authentication import CsrfEnforcingSessionAuthentication


def test_access_constraints_include_scope_shape_and_protect_on_role_permission() -> None:
    assert {"roles_org_id_uniq", "roles_org_code_uniq"}.issubset(
        {c.name for c in Role._meta.constraints}
    )
    assert "role_permissions_org_role_perm_uniq" in {
        c.name for c in RolePermission._meta.constraints
    }
    assert RolePermission._meta.get_field("role").remote_field.on_delete is models.PROTECT
    assert {
        "user_roles_org_id_uniq",
        "user_roles_valid_scope_shape",
        "user_roles_active_org_uniq",
        "user_roles_active_branch_uniq",
        "user_roles_active_warehouse_uniq",
    }.issubset({c.name for c in UserRole._meta.constraints})


def test_has_scoped_permission_matrix() -> None:
    br_a, br_b = uuid4(), uuid4()
    wh_a, wh_b = uuid4(), uuid4()

    org_grant = GrantSnapshot(frozenset({"order.confirm"}), RoleScopeType.ORG, True)
    assert has_scoped_permission([org_grant], "order.confirm", branch_id=br_a)
    assert has_scoped_permission([org_grant], "order.confirm", warehouse_id=wh_b)
    assert not has_scoped_permission([org_grant], "period.close", branch_id=br_a)

    revoked_grant = GrantSnapshot(frozenset({"order.confirm"}), RoleScopeType.ORG, False)
    assert not has_scoped_permission([revoked_grant], "order.confirm", branch_id=br_a)

    branch_grant = GrantSnapshot(
        frozenset({"stock.read"}), RoleScopeType.BRANCH, True, branch_id=br_a
    )
    assert has_scoped_permission([branch_grant], "stock.read", branch_id=br_a)
    assert has_scoped_permission(
        [branch_grant], "stock.read", warehouse_id=wh_a, warehouse_branch_id=br_a
    )
    assert not has_scoped_permission([branch_grant], "stock.read", branch_id=br_b)
    assert not has_scoped_permission(
        [branch_grant], "stock.read", warehouse_id=wh_b, warehouse_branch_id=br_b
    )
    assert not has_scoped_permission(
        [branch_grant], "stock.read", branch_id=br_a, warehouse_id=wh_b, warehouse_branch_id=br_b
    )

    wh_grant = GrantSnapshot(
        frozenset({"stock.issue"}), RoleScopeType.WAREHOUSE, True, warehouse_id=wh_a
    )
    assert has_scoped_permission([wh_grant], "stock.issue", warehouse_id=wh_a)
    assert has_scoped_permission(
        [wh_grant], "stock.issue", branch_id=br_a, warehouse_id=wh_a, warehouse_branch_id=br_a
    )
    assert not has_scoped_permission(
        [wh_grant], "stock.issue", branch_id=br_b, warehouse_id=wh_a, warehouse_branch_id=br_a
    )
    assert not has_scoped_permission([wh_grant], "stock.issue", warehouse_id=wh_b)
    assert not has_scoped_permission([wh_grant], "stock.issue", branch_id=br_a)
    assert not has_scoped_permission([], "order.confirm")


def test_login_serializer_enforces_exclusive_mode() -> None:
    assert not LoginSerializer(data={"password": "x"}).is_valid()
    assert not LoginSerializer(
        data={"email": "a@b.com", "organization_slug": "org", "staff_username": "u", "password": "x"}
    ).is_valid()
    assert not LoginSerializer(data={"organization_slug": "org", "password": "x"}).is_valid()
    assert LoginSerializer(data={"email": "a@b.com", "password": "x"}).is_valid()
    assert LoginSerializer(
        data={"organization_slug": "org-a", "staff_username": "cashier", "password": "x"}
    ).is_valid()


def test_csrf_endpoint_and_consistent_csrf_error_code() -> None:
    resp = APIClient().get("/api/v1/auth/csrf/")
    assert resp.status_code == 200
    assert resp.json()["csrf_token"]
    assert "csrftoken" in resp.cookies

    auth = CsrfEnforcingSessionAuthentication()
    with (
        patch(
            "rest_framework.authentication.SessionAuthentication.enforce_csrf",
            side_effect=exceptions.PermissionDenied("CSRF Failed: bad token"),
        ),
        pytest.raises(PermissionDeniedError) as exc_info,
    ):
        auth.enforce_csrf(MagicMock())
    assert exc_info.value.error_code == "csrf_failed"
    assert exc_info.value.status_code == 403


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
def test_login_returns_generic_401_and_manages_active_org_session() -> None:
    client = APIClient()
    with patch("apps.access.api._authenticate_dual_mode", return_value=(None, None)):
        resp = client.post(
            "/api/v1/auth/login/",
            {"email": "missing@example.invalid", "password": "wrong"},
            format="json",
        )
    assert resp.status_code == 401
    assert resp.json()["error_code"] == "unauthorized"
    assert resp.json()["message"] == INVALID_CREDENTIALS_MSG

    csrf_client = APIClient(enforce_csrf_checks=True)
    csrf_resp = csrf_client.post(
        "/api/v1/auth/login/",
        {"email": "owner@example.invalid", "password": "pw"},
        format="json",
    )
    assert csrf_resp.status_code == 403
    assert csrf_resp.json()["error_code"] == "csrf_failed"

    staff = User(display_name="Staff One", is_active=True)
    org_id = uuid4()
    fake_session: dict[str, object] = {}

    def _fake_login(request: object, _user: object, backend: str = "") -> None:
        request.session = fake_session  # type: ignore[attr-defined]

    with (
        patch("apps.access.api._authenticate_dual_mode", return_value=(staff, org_id)),
        patch("apps.access.api.login", side_effect=_fake_login),
    ):
        staff_resp = client.post(
            "/api/v1/auth/login/",
            {"organization_slug": "org-a", "staff_username": "cashier", "password": "pw"},
            format="json",
        )
    assert staff_resp.status_code == 200
    assert staff_resp.json()["active_organization_id"] == str(org_id)
    assert fake_session[ACTIVE_ORG_SESSION_KEY] == str(org_id)

    with (
        patch("apps.access.api._authenticate_dual_mode", return_value=(staff, None)),
        patch("apps.access.api.login", side_effect=_fake_login),
    ):
        email_resp = client.post(
            "/api/v1/auth/login/",
            {"email": "owner@example.invalid", "password": "pw"},
            format="json",
        )
    assert email_resp.status_code == 200
    assert email_resp.json()["active_organization_id"] is None
    assert ACTIVE_ORG_SESSION_KEY not in fake_session


def test_me_clears_revoked_or_malformed_session_org_id() -> None:
    user = User(
        email="owner@example.invalid",
        email_normalized="owner@example.invalid",
        display_name="Owner",
        is_active=True,
    )
    org_id = uuid4()
    factory = APIRequestFactory()
    view = MeView.as_view()

    for raw_org_id in (str(org_id), "not-a-uuid"):
        request_session: dict[str, object] = {ACTIVE_ORG_SESSION_KEY: raw_org_id}
        req = factory.get("/api/v1/auth/me/")
        req.session = request_session
        force_authenticate(req, user=user)
        with patch("apps.access.api._has_active_membership", return_value=False):
            resp = view(req)
        assert resp.status_code == 200
        assert resp.data["active_organization_id"] is None
        assert ACTIVE_ORG_SESSION_KEY not in request_session


def test_switch_organization_denies_without_active_membership_even_for_superuser() -> None:
    superuser = User(
        email="root@example.invalid",
        email_normalized="root@example.invalid",
        is_superuser=True,
        is_staff=True,
        is_active=True,
    )
    client = APIClient()
    client.force_authenticate(user=superuser)
    with patch("apps.access.api._has_active_membership", return_value=False):
        resp = client.post(
            "/api/v1/auth/switch-organization/",
            {"organization_id": str(uuid4())},
            format="json",
        )
    assert resp.status_code == 403
    assert resp.json()["error_code"] == "permission_denied"
    assert hasattr(LoginView, "dispatch")
    assert hasattr(SwitchOrganizationView, "dispatch")


@pytest.mark.parametrize("path", ["/api/v1/auth/me/", "/api/v1/auth/organizations/", "/api/v1/auth/logout/"])
def test_auth_endpoints_require_session(path: str) -> None:
    client = APIClient()
    resp = client.get(path) if path.endswith(("/me/", "/organizations/")) else client.post(path)
    assert resp.status_code in {401, 403}


def test_my_organizations_filters_active_orgs_and_auth_pads_timing() -> None:
    user = User(email_normalized="owner@example.invalid", display_name="Owner", is_active=True)
    org_a, org_b = uuid4(), uuid4()
    mem_a, mem_b = uuid4(), uuid4()
    req = APIRequestFactory().get("/api/v1/auth/organizations/")
    force_authenticate(req, user=user)
    with (
        patch(
            "apps.access.api.active_memberships_for_user",
            return_value=[
                UserMembershipSummary(org_a, "active-org", mem_a, "ACTIVE"),
                UserMembershipSummary(org_b, "suspended-org", mem_b, "ACTIVE"),
            ],
        ),
        patch("apps.access.api.Organization.objects.filter") as mock_org_filter,
    ):
        mock_org_filter.return_value = [
            MagicMock(id=org_a, slug="active-org", legal_name="Active Org Pvt Ltd", status=OrganizationStatus.ACTIVE)
        ]
        resp = MyOrganizationsView.as_view()(req)
    assert resp.status_code == 200
    assert resp.data == {
        "results": [
            {
                "organization_id": str(org_a),
                "slug": "active-org",
                "legal_name": "Active Org Pvt Ltd",
                "membership_id": str(mem_a),
            }
        ]
    }

    with (
        patch("apps.access.api.Organization.objects.filter") as mock_org_qs,
        patch("apps.access.api.check_password", return_value=False) as mock_check_pw,
    ):
        mock_org_qs.return_value.first.return_value = None
        res_user, res_org = _authenticate_dual_mode(
            {"organization_slug": "suspended-org", "staff_username": "cashier", "password": "pw"}
        )
    assert (res_user, res_org) == (None, None)
    mock_check_pw.assert_called_once()
