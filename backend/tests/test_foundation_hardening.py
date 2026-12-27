# test_foundation_hardening.py - Verifies RBAC scope, IntegrityError, optimistic lock, payment, CSV, and audit fixes.
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from django.db import IntegrityError
from django.test import override_settings
from django.urls import resolve
from rest_framework import status
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.access.api import RevokeUserRoleView
from apps.access.services import GrantSnapshot
from apps.configuration.api import ActivateConfigurationVersionView
from apps.finance.api import AllocatePaymentView, PaymentSerializer
from apps.finance.models import AccountType, PaymentDirection
from apps.masters.api import ImportCsvPreviewView
from apps.procurement.api import ApprovePurchaseOrderView
from apps.sales.api import ConfirmSalesOrderView
from common.api.tenant_views import (
    ACTIVE_ORG_SESSION_KEY,
    TenantContext,
    TenantDetailView,
    TenantListCreateView,
    filter_queryset_by_location_grants,
)
from common.decimal_utils import require_decimal


def test_require_decimal_shared_validator() -> None:
    assert require_decimal(Decimal("12.34"), "x") == Decimal("12.34")
    with pytest.raises(TypeError):
        require_decimal(True, "x")
    with pytest.raises(TypeError):
        require_decimal(1.5, "x")
    with pytest.raises(ValueError):
        require_decimal(Decimal("NaN"), "x")


def test_branch_grant_filters_queryset() -> None:
    br_a, br_b = uuid4(), uuid4()
    ctx = TenantContext(
        organization_id=uuid4(),
        membership_id=uuid4(),
        user_id=uuid4(),
        grants=(
            GrantSnapshot(
                permission_codes=frozenset({"sales.order.read"}),
                scope_type="BRANCH",
                is_active=True,
                branch_id=br_a,
            ),
        ),
    )
    qs = MagicMock()
    filter_queryset_by_location_grants(qs, ctx, "sales.order.read", branch_field="branch")
    qs.filter.assert_called_once()
    assert br_a in qs.filter.call_args.args[0].children[0][1]
    assert br_b not in qs.filter.call_args.args[0].children[0][1]


def test_tenant_create_maps_integrity_error_to_409() -> None:
    class _FakeSerializer:
        def __init__(self, *args: object, **kwargs: object) -> None:
            self.validated_data: dict[str, object] = {}

        def is_valid(self, *, raise_exception: bool = False) -> bool:
            return True

        def save(self, **kwargs: object) -> object:
            raise IntegrityError("duplicate key")

    class _FakeView(TenantListCreateView):
        model = SimpleNamespace(_meta=SimpleNamespace(db_table="fake_tbl"))
        serializer_class = _FakeSerializer  # type: ignore[assignment]
        write_permission = "fake.write"

    org_id, mem_id, user_id = uuid4(), uuid4(), uuid4()
    grants = (GrantSnapshot(frozenset({"fake.write"}), "ORG", True),)
    req = APIRequestFactory().post("/fake/", {}, format="json")
    req.session = {ACTIVE_ORG_SESSION_KEY: str(org_id)}
    force_authenticate(req, user=SimpleNamespace(pk=user_id, is_authenticated=True))
    with (
        patch("common.api.tenant_views.transaction.atomic"),
        patch("common.api.tenant_views.set_tenant_context"),
        patch("common.api.tenant_views.Membership.objects.filter") as mock_mem,
        patch("common.api.tenant_views._load_grants", return_value=grants),
    ):
        mock_mem.return_value.only.return_value.first.return_value = SimpleNamespace(id=mem_id)
        resp = _FakeView.as_view()(req)
    assert resp.status_code == status.HTTP_409_CONFLICT
    assert resp.data["error_code"] == "constraint_violation"


def test_tenant_detail_patch_rejects_stale_version() -> None:
    class _FakeView(TenantDetailView):
        model = MagicMock(_meta=SimpleNamespace(db_table="fake_tbl"))
        serializer_class = MagicMock()
        write_permission = "fake.write"

    org_id, mem_id, user_id, pk = uuid4(), uuid4(), uuid4(), uuid4()
    grants = (GrantSnapshot(frozenset({"fake.write"}), "ORG", True),)
    req = APIRequestFactory().patch(f"/fake/{pk}/", {"version": 1}, format="json")
    req.session = {ACTIVE_ORG_SESSION_KEY: str(org_id)}
    force_authenticate(req, user=SimpleNamespace(pk=user_id, is_authenticated=True))
    with (
        patch("common.api.tenant_views.transaction.atomic"),
        patch("common.api.tenant_views.set_tenant_context"),
        patch("common.api.tenant_views.Membership.objects.filter") as mock_mem,
        patch("common.api.tenant_views._load_grants", return_value=grants),
    ):
        mock_mem.return_value.only.return_value.first.return_value = SimpleNamespace(id=mem_id)
        _FakeView.model.objects.filter.return_value.select_for_update.return_value.first.return_value = (
            SimpleNamespace(pk=pk, version=2)
        )
        resp = _FakeView.as_view()(req, pk=pk)
    assert resp.status_code == status.HTTP_409_CONFLICT
    assert resp.data["error_code"] == "stale_version"


def test_payment_serializer_rejects_mismatched_party_and_non_asset_account() -> None:
    ser = PaymentSerializer()
    with pytest.raises(Exception, match="Inbound payment requires a customer"):
        ser.validate(
            {
                "amount": Decimal("10.00"),
                "direction": PaymentDirection.INBOUND,
                "customer": None,
                "supplier": SimpleNamespace(id=uuid4()),
                "cash_bank_account": SimpleNamespace(account_type=AccountType.ASSET, posting_allowed=True),
            }
        )
    with pytest.raises(Exception, match="ASSET"):
        ser.validate(
            {
                "amount": Decimal("10.00"),
                "direction": PaymentDirection.INBOUND,
                "customer": SimpleNamespace(id=uuid4()),
                "supplier": None,
                "cash_bank_account": SimpleNamespace(account_type=AccountType.INCOME, posting_allowed=True),
            }
        )


def test_allocate_payment_requires_idempotency_key_and_posted_status() -> None:
    org_id, mem_id, user_id = uuid4(), uuid4(), uuid4()
    grants = (GrantSnapshot(frozenset({"finance.payment.allocate"}), "ORG", True),)
    req_no_key = APIRequestFactory().post("/api/v1/finance/payment-allocations/allocate/", {}, format="json")
    req_no_key.session = {ACTIVE_ORG_SESSION_KEY: str(org_id)}
    force_authenticate(req_no_key, user=SimpleNamespace(pk=user_id, is_authenticated=True))
    resp_no_key = AllocatePaymentView.as_view()(req_no_key)
    assert resp_no_key.status_code == status.HTTP_400_BAD_REQUEST

    req = APIRequestFactory().post(
        "/api/v1/finance/payment-allocations/allocate/",
        {
            "payment_id": str(uuid4()),
            "open_item_id": str(uuid4()),
            "amount": "10.00",
            "allocation_date": date.today().isoformat(),
        },
        format="json",
        HTTP_IDEMPOTENCY_KEY="idem-1",
    )
    req.session = {ACTIVE_ORG_SESSION_KEY: str(org_id)}
    force_authenticate(req, user=SimpleNamespace(pk=user_id, is_authenticated=True))
    with (
        patch("common.api.tenant_views.transaction.atomic"),
        patch("common.api.tenant_views.set_tenant_context"),
        patch("common.api.tenant_views.Membership.objects.filter") as mock_mem,
        patch("common.api.tenant_views._load_grants", return_value=grants),
        patch("apps.finance.api.IdempotencyKey.objects.select_for_update") as mock_idem,
        patch("apps.finance.api.IdempotencyKey.objects.create"),
        patch("apps.finance.api.Payment.objects.select_for_update") as mock_pay,
        patch("apps.finance.api.OpenItem.objects.select_for_update") as mock_oi,
    ):
        mock_mem.return_value.only.return_value.first.return_value = SimpleNamespace(id=mem_id)
        mock_idem.return_value.filter.return_value.first.return_value = None
        mock_pay.return_value.filter.return_value.first.return_value = SimpleNamespace(status="DRAFT")
        mock_oi.return_value.filter.return_value.first.return_value = SimpleNamespace()
        resp = AllocatePaymentView.as_view()(req)
    assert resp.status_code == status.HTTP_409_CONFLICT
    assert resp.data["error_code"] == "invalid_payment_state"


def test_po_approval_enforces_sod_and_new_routes_resolve() -> None:
    assert resolve("/api/v1/finance/reports/aging/").url_name == "api-v1-aging-report"
    assert resolve("/api/v1/finance/reports/trial-balance/").url_name == "api-v1-trial-balance-report"
    assert resolve("/api/v1/sales/order-items/").url_name == "api-v1-sales-order-items"
    assert resolve("/api/v1/procurement/order-items/").url_name == "api-v1-purchase-order-items"
    assert resolve("/api/v1/finance/invoice-items/").url_name == "api-v1-invoice-items"
    assert resolve("/api/v1/tenancy/invitations/").url_name == "api-v1-invitations"
    assert resolve(f"/api/v1/access/user-roles/{uuid4()}/revoke/").url_name == "api-v1-user-role-revoke"
    assert ActivateConfigurationVersionView is not None
    assert ConfirmSalesOrderView is not None
    assert ImportCsvPreviewView is not None
    assert RevokeUserRoleView is not None

    org_id, mem_id, user_id, po_id = uuid4(), uuid4(), uuid4(), uuid4()
    grants = (GrantSnapshot(frozenset({"procurement.order.approve"}), "ORG", True),)
    req = APIRequestFactory().post(f"/api/v1/procurement/orders/{po_id}/approve/", {}, format="json")
    req.session = {ACTIVE_ORG_SESSION_KEY: str(org_id)}
    force_authenticate(req, user=SimpleNamespace(pk=user_id, is_authenticated=True))
    with (
        patch("common.api.tenant_views.transaction.atomic"),
        patch("common.api.tenant_views.set_tenant_context"),
        patch("common.api.tenant_views.Membership.objects.filter") as mock_mem,
        patch("common.api.tenant_views._load_grants", return_value=grants),
        patch("apps.procurement.api.PurchaseOrder.objects.select_for_update") as mock_po,
    ):
        mock_mem.return_value.only.return_value.first.return_value = SimpleNamespace(id=mem_id)
        mock_po.return_value.filter.return_value.first.return_value = SimpleNamespace(
            pk=po_id, status="DRAFT", created_by_id=mem_id, branch_id=uuid4()
        )
        resp = ApprovePurchaseOrderView.as_view()(req, pk=po_id)
    assert resp.status_code == status.HTTP_403_FORBIDDEN
    assert resp.data["error_code"] == "separation_of_duties_violation"


@override_settings(REST_FRAMEWORK={"DEFAULT_THROTTLE_RATES": {"login": "20/min"}})
def test_login_throttle_configured() -> None:
    from apps.access.api import LoginView

    assert LoginView.throttle_scope == "login"
