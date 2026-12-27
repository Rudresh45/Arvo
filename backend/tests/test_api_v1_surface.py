# test_api_v1_surface.py - Verifies v1 serializer bindings, tenant guards, policy gates, and approval SoD.
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from uuid import uuid4

from django.urls import resolve
from rest_framework import status
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.access.services import GrantSnapshot
from apps.finance.api import PolicyGatedInvoicePostView
from apps.posting.api import PolicyGatedQuickPostView
from apps.taxation.api import SubmitExternalTaxDocumentView
from apps.workflow.api import DecideApprovalRequestView
from common.api.tenant_views import ACTIVE_ORG_SESSION_KEY, TenantContext
from config.api_v1 import urlpatterns


def test_all_v1_serializers_bind_cleanly() -> None:
    seen = 0
    for pattern in urlpatterns:
        view_cls = getattr(pattern.callback, "view_class", None)
        if view_cls is None:
            continue
        ser_cls = getattr(view_cls, "serializer_class", None)
        if ser_cls is not None:
            fields = ser_cls().fields
            assert len(fields) > 0, f"Empty serializer on {pattern.name}"
            seen += 1
    assert seen >= 40
    assert resolve("/api/v1/finance/invoices/").url_name == "api-v1-invoices"


def test_protected_endpoint_rejects_missing_tenant_context() -> None:
    factory = APIRequestFactory()
    request = factory.get("/api/v1/finance/invoices/")
    request.session = {}
    user = SimpleNamespace(pk=uuid4(), is_authenticated=True)
    force_authenticate(request, user=user)
    response = resolve("/api/v1/finance/invoices/").func(request)
    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert response.data["error_code"] == "tenant_context_required"


def test_policy_and_tax_gates_fail_closed() -> None:
    factory = APIRequestFactory()
    org_id = uuid4()
    mem_id = uuid4()
    user_id = uuid4()
    user = SimpleNamespace(pk=user_id, is_authenticated=True)
    ctx = TenantContext(
        organization_id=org_id,
        membership_id=mem_id,
        user_id=user_id,
        grants=(
            GrantSnapshot(
                permission_codes=frozenset({"posting.quick_sale", "taxation.submit", "finance.invoice.post"}),
                scope_type="ORG",
                is_active=True,
            ),
        ),
    )

    with (
        patch("common.api.tenant_views.transaction.atomic"),
        patch("common.api.tenant_views.set_tenant_context"),
        patch("common.api.tenant_views.Membership.objects.filter") as mock_mem,
        patch("common.api.tenant_views._load_grants", return_value=ctx.grants),
    ):
        mock_mem.return_value.only.return_value.first.return_value = SimpleNamespace(id=mem_id)

        req_quick = factory.post("/api/v1/posting/quick-sale/", {}, format="json")
        req_quick.session = {ACTIVE_ORG_SESSION_KEY: str(org_id)}
        force_authenticate(req_quick, user=user)
        resp_quick = PolicyGatedQuickPostView.as_view(required_permission="posting.quick_sale")(req_quick)
        assert resp_quick.status_code == status.HTTP_409_CONFLICT
        assert resp_quick.data["error_code"] == "policy_approval_required"

        req_tax = factory.post("/api/v1/taxation/external-documents/submit/", {}, format="json")
        req_tax.session = {ACTIVE_ORG_SESSION_KEY: str(org_id)}
        force_authenticate(req_tax, user=user)
        resp_tax = SubmitExternalTaxDocumentView.as_view()(req_tax)
        assert resp_tax.status_code == status.HTTP_409_CONFLICT
        assert resp_tax.data["error_code"] == "tax_provider_approval_required"

        inv_id = uuid4()
        with patch("apps.finance.api.Invoice.objects.filter") as mock_inv:
            mock_inv.return_value.exists.return_value = True
            req_inv = factory.post(f"/api/v1/finance/invoices/{inv_id}/post/", {}, format="json")
            req_inv.session = {ACTIVE_ORG_SESSION_KEY: str(org_id)}
            force_authenticate(req_inv, user=user)
            resp_inv = PolicyGatedInvoicePostView.as_view()(req_inv, pk=inv_id)
            assert resp_inv.status_code == status.HTTP_409_CONFLICT
            assert resp_inv.data["error_code"] == "policy_approval_required"


def test_approval_decision_enforces_separation_of_duties() -> None:
    factory = APIRequestFactory()
    org_id = uuid4()
    mem_id = uuid4()
    user_id = uuid4()
    apreq_id = uuid4()
    user = SimpleNamespace(pk=user_id, is_authenticated=True)
    grants = (
        GrantSnapshot(
            permission_codes=frozenset({"workflow.approval.decide"}),
            scope_type="ORG",
            is_active=True,
        ),
    )
    fake_apreq = MagicMock(id=apreq_id, state="PENDING", requested_by_id=mem_id)
    with (
        patch("common.api.tenant_views.transaction.atomic"),
        patch("common.api.tenant_views.set_tenant_context"),
        patch("common.api.tenant_views.Membership.objects.filter") as mock_mem,
        patch("common.api.tenant_views._load_grants", return_value=grants),
        patch("apps.workflow.api.ApprovalRequest.objects.select_for_update") as mock_apreq,
    ):
        mock_mem.return_value.only.return_value.first.return_value = SimpleNamespace(id=mem_id)
        mock_apreq.return_value.filter.return_value.first.return_value = fake_apreq
        req = factory.post(
            f"/api/v1/workflow/approvals/{apreq_id}/decide/",
            {"step_no": 1, "action": "APPROVE"},
            format="json",
        )
        req.session = {ACTIVE_ORG_SESSION_KEY: str(org_id)}
        force_authenticate(req, user=user)
        resp = DecideApprovalRequestView.as_view()(req, pk=apreq_id)
        assert resp.status_code == status.HTTP_403_FORBIDDEN
        assert resp.data["error_code"] == "separation_of_duties_violation"
