# test_live_pg_api_auth.py - Verifies auth, CSRF, org switching, RBAC, and math on live PostgreSQL as runtime role.
import os
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, timedelta
from decimal import Decimal
from urllib.parse import urlparse
from uuid import uuid4

import psycopg
import pytest
from django.core.management import call_command
from django.db import connections, transaction
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.access.models import Permission, Role, RolePermission, RoleScopeType, UserRole
from apps.configuration.models import ConfigurationVersion, ConfigVersionStatus
from apps.configuration.services import compute_config_checksum
from apps.finance.models import Invoice, OpenItem, OpenItemDirection, SupplierBill, SupplierBillItem
from apps.identity.models import User
from apps.masters.models import Customer, Product, ProductVariant, Supplier, UnitOfMeasure
from apps.posting.management.commands.run_worker_once import process_claimed_job
from apps.posting.models import DurableJob, DurableJobStatus
from apps.procurement.models import GoodsReceipt, GoodsReceiptItem, PurchaseOrder, PurchaseOrderItem
from apps.sales.models import SalesOrder, SalesOrderItem
from apps.tenancy.models import (
    Branch,
    Membership,
    MembershipStatus,
    Organization,
    OrganizationStatus,
    Warehouse,
)
from common.db.tenant_context import set_tenant_context

MIGRATOR_DSN = os.environ.get("ARVO_BACKEND_TEST_MIGRATOR_DSN")
RUNTIME_DSN = os.environ.get("ARVO_BACKEND_TEST_RUNTIME_DSN")

pytestmark = pytest.mark.skipif(
    not (MIGRATOR_DSN and RUNTIME_DSN),
    reason="isolated arvo_backend_test DSNs not configured",
)


def _db_dict_from_dsn(dsn: str) -> dict[str, object]:
    parsed = urlparse(dsn)
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": parsed.path.lstrip("/"),
        "USER": parsed.username or "",
        "PASSWORD": parsed.password or "",
        "HOST": parsed.hostname or "127.0.0.1",
        "PORT": str(parsed.port or 5432),
        "CONN_MAX_AGE": 0,
        "OPTIONS": {"connect_timeout": 5},
    }


@contextmanager
def _use_dsn(dsn: str, django_db_blocker: object) -> Iterator[None]:
    conn = connections["default"]
    original_settings = dict(connections.settings["default"])
    original_dict = dict(conn.settings_dict)
    connections.close_all()
    new_cfg = {**original_dict, **_db_dict_from_dsn(dsn)}
    connections.settings["default"] = new_cfg
    conn.settings_dict.update(new_cfg)
    try:
        with django_db_blocker.unblock():  # type: ignore[attr-defined]
            yield
    finally:
        connections.close_all()
        connections.settings["default"] = original_settings
        conn.settings_dict.update(original_dict)


def _csrf_post(client: APIClient, path: str, payload: dict[str, object]) -> object:
    csrf_resp = client.get("/api/v1/auth/csrf/")
    assert csrf_resp.status_code == 200
    token = csrf_resp.json()["csrf_token"]
    return client.post(path, payload, format="json", HTTP_X_CSRFTOKEN=token)


def _csrf_patch(client: APIClient, path: str, payload: dict[str, object]) -> object:
    csrf_resp = client.get("/api/v1/auth/csrf/")
    assert csrf_resp.status_code == 200
    token = csrf_resp.json()["csrf_token"]
    return client.patch(path, payload, format="json", HTTP_X_CSRFTOKEN=token)


def test_live_pg_dual_mode_login_org_switch_and_logout_as_runtime(
    django_db_blocker: object,
) -> None:
    assert MIGRATOR_DSN and RUNTIME_DSN
    tag = uuid4().hex[:8]
    password = "StrongLivePgPass123!"
    with psycopg.connect(MIGRATOR_DSN) as conn, conn.cursor() as cur:
        cur.execute("SELECT current_database()")
        assert cur.fetchone() == ("arvo_backend_test",)

    with _use_dsn(MIGRATOR_DSN, django_db_blocker):
        call_command("seed_rbac")
        owner = User.objects.create_user(
            email=f"owner.{tag}@example.invalid",
            password=password,
            display_name="PG Owner",
            is_superuser=True,
            is_staff=True,
            is_email_verified=True,
        )
        org_active = Organization.objects.create(
            slug=f"pg-active-{tag}",
            legal_name="PG Active Traders",
            status=OrganizationStatus.ACTIVE,
            owner_user=owner,
        )
        org_suspended = Organization.objects.create(
            slug=f"pg-susp-{tag}",
            legal_name="PG Suspended Traders",
            status=OrganizationStatus.SUSPENDED,
            owner_user=owner,
        )
        org_other = Organization.objects.create(
            slug=f"pg-other-{tag}",
            legal_name="PG Other Traders",
            status=OrganizationStatus.ACTIVE,
        )
        with transaction.atomic():
            set_tenant_context(connections["default"], org_active.id)
            Membership.objects.create(
                organization=org_active,
                user=owner,
                staff_username="owner.staff",
                status=MembershipStatus.ACTIVE,
            )
        with transaction.atomic():
            set_tenant_context(connections["default"], org_suspended.id)
            Membership.objects.create(
                organization=org_suspended,
                user=owner,
                staff_username="susp.staff",
                status=MembershipStatus.ACTIVE,
            )
        call_command("seed_rbac", organization_slug=org_active.slug)

    with _use_dsn(RUNTIME_DSN, django_db_blocker):
        client = APIClient(enforce_csrf_checks=True)
        no_csrf = client.post(
            "/api/v1/auth/login/",
            {"email": owner.email_normalized, "password": password},
            format="json",
        )
        assert no_csrf.status_code == 403
        assert no_csrf.json()["error_code"] == "csrf_failed"

        bad_pw = _csrf_post(
            client, "/api/v1/auth/login/", {"email": owner.email_normalized, "password": "wrong"}
        )
        assert bad_pw.status_code == 401

        ok_login = _csrf_post(
            client, "/api/v1/auth/login/", {"email": owner.email_normalized, "password": password}
        )
        assert ok_login.status_code == 200
        assert ok_login.json()["active_organization_id"] is None

        orgs_resp = client.get("/api/v1/auth/organizations/")
        assert orgs_resp.status_code == 200
        assert [o["organization_id"] for o in orgs_resp.json()["results"]] == [str(org_active.id)]

        denied_other = _csrf_post(
            client, "/api/v1/auth/switch-organization/", {"organization_id": str(org_other.id)}
        )
        assert denied_other.status_code == 403

        denied_susp = _csrf_post(
            client, "/api/v1/auth/switch-organization/", {"organization_id": str(org_suspended.id)}
        )
        assert denied_susp.status_code == 403

        sw_ok = _csrf_post(
            client, "/api/v1/auth/switch-organization/", {"organization_id": str(org_active.id)}
        )
        assert sw_ok.status_code == 200

        me_resp = client.get("/api/v1/auth/me/")
        assert me_resp.status_code == 200
        assert me_resp.json()["active_organization_slug"] == org_active.slug

        inv_resp = client.get("/api/v1/finance/invoices/")
        assert inv_resp.status_code == 200
        assert inv_resp.json()["results"] == []

        logout_resp = _csrf_post(client, "/api/v1/auth/logout/", {})
        assert logout_resp.status_code == 200
        unauth_me = client.get("/api/v1/auth/me/")
        assert unauth_me.status_code == 401
        assert unauth_me.json()["error_code"] == "unauthorized"

        susp_staff = _csrf_post(
            client,
            "/api/v1/auth/login/",
            {"organization_slug": org_suspended.slug, "staff_username": "susp.staff", "password": password},
        )
        assert susp_staff.status_code == 401

        ok_staff = _csrf_post(
            client,
            "/api/v1/auth/login/",
            {"organization_slug": org_active.slug, "staff_username": "owner.staff", "password": password},
        )
        assert ok_staff.status_code == 200
        assert ok_staff.json()["active_organization_id"] == str(org_active.id)


def test_live_pg_branch_rbac_draft_lock_math_and_aging_sql_as_runtime(
    django_db_blocker: object,
) -> None:
    assert MIGRATOR_DSN and RUNTIME_DSN
    tag = uuid4().hex[:8]
    password = "StrongLivePgPass123!"

    with _use_dsn(MIGRATOR_DSN, django_db_blocker):
        call_command("seed_rbac")
        clerk = User.objects.create_user(
            email=f"clerk.{tag}@example.invalid",
            password=password,
            display_name="Branch Clerk",
            is_email_verified=True,
        )
        tenant_b_user = User.objects.create_user(
            email=f"tenantb.{tag}@example.invalid",
            password=password,
            display_name="Tenant B",
            is_email_verified=True,
        )
        org_a = Organization.objects.create(
            slug=f"rbac-a-{tag}",
            legal_name="Org A",
            status=OrganizationStatus.ACTIVE,
        )
        org_b = Organization.objects.create(
            slug=f"rbac-b-{tag}",
            legal_name="Org B",
            status=OrganizationStatus.ACTIVE,
            owner_user=tenant_b_user,
        )
        with transaction.atomic():
            set_tenant_context(connections["default"], org_a.id)
            mem_a = Membership.objects.create(
                organization=org_a, user=clerk, staff_username="clerk.a", status=MembershipStatus.ACTIVE
            )
            br_a = Branch.objects.create(organization=org_a, code="BRA", name="Branch A")
            br_b = Branch.objects.create(organization=org_a, code="BRB", name="Branch B")
            wh_a = Warehouse.objects.create(organization=org_a, branch=br_a, code="WHA", name="WH A")
            wh_b = Warehouse.objects.create(organization=org_a, branch=br_b, code="WHB", name="WH B")
            cfg = ConfigurationVersion.objects.create(
                organization=org_a,
                number=1,
                config={"v": 1},
                checksum=compute_config_checksum({"v": 1}),
                status=ConfigVersionStatus.ACTIVE,
            )
            uom = UnitOfMeasure.objects.create(organization=org_a, code="NOS", label="Numbers")
            prod = Product.objects.create(organization=org_a, code="P1", name="Cement")
            var = ProductVariant.objects.create(
                organization=org_a, product=prod, sku="CEM-50", base_uom=uom
            )
            cust = Customer.objects.create(organization=org_a, code="C1", name="Cust One")
            so_b = SalesOrder.objects.create(
                organization=org_a,
                branch=br_b,
                document_date=date(2026, 12, 1),
                configuration=cfg,
                created_by=mem_a,
                customer=cust,
            )
            inv = Invoice.objects.create(
                organization=org_a,
                branch=br_a,
                document_date=date(2026, 11, 1),
                due_date=date(2026, 11, 15),
                configuration=cfg,
                created_by=mem_a,
                customer=cust,
                status="POSTED",
                grand_total=Decimal("500.00"),
            )
            OpenItem.objects.create(
                organization=org_a,
                direction=OpenItemDirection.AR,
                invoice=inv,
                customer=cust,
                original_amount=Decimal("500.00"),
                outstanding_amount=Decimal("500.00"),
                issue_date=date(2026, 11, 1),
                due_date=date(2026, 11, 15),
            )
            role = Role.objects.create(organization=org_a, code="SALES_BR_A", name="Sales Branch A")
            for pcode in ("sales.order.read", "sales.order.manage", "sales.order.confirm", "finance.report.read"):
                perm = Permission.objects.get(code=pcode)
                RolePermission.objects.create(organization=org_a, role=role, permission=perm)
            UserRole.objects.create(
                organization=org_a,
                membership=mem_a,
                role=role,
                scope_type=RoleScopeType.BRANCH,
                branch=br_a,
                granted_by=mem_a,
            )

        with transaction.atomic():
            set_tenant_context(connections["default"], org_b.id)
            Membership.objects.create(
                organization=org_b, user=tenant_b_user, staff_username="owner.b", status=MembershipStatus.ACTIVE
            )
        call_command("seed_rbac", organization_slug=org_b.slug)

    with _use_dsn(RUNTIME_DSN, django_db_blocker):
        client_a = APIClient(enforce_csrf_checks=True)
        assert (
            _csrf_post(
                client_a,
                "/api/v1/auth/login/",
                {"organization_slug": org_a.slug, "staff_username": "clerk.a", "password": password},
            ).status_code
            == 200
        )

        # Cannot create order in Branch B
        assert (
            _csrf_post(
                client_a,
                "/api/v1/sales/orders/",
                {
                    "branch": str(br_b.id),
                    "document_date": "2026-12-20",
                    "configuration": str(cfg.id),
                    "customer": str(cust.id),
                },
            ).status_code
            == 403
        )

        # Can create DRAFT order in Branch A
        so_resp = _csrf_post(
            client_a,
            "/api/v1/sales/orders/",
            {
                "branch": str(br_a.id),
                "document_date": "2026-12-20",
                "configuration": str(cfg.id),
                "customer": str(cust.id),
            },
        )
        assert so_resp.status_code == 201
        so_a_id = so_resp.json()["id"]

        # Branch A user cannot pair Branch A order with Branch B warehouse (fixes OR bypass)
        cross_wh_line = _csrf_post(
            client_a,
            "/api/v1/sales/order-items/",
            {
                "sales_order": so_a_id,
                "fulfillment_warehouse": str(wh_b.id),
                "line_no": 1,
                "variant": str(var.id),
                "uom": str(uom.id),
                "quantity": "2.000000",
                "uom_factor": "10.000000",
                "unit_price": "150.00",
            },
        )
        assert cross_wh_line.status_code == 403

        # Branch A user cannot add line to Branch B order
        cross_br_line = _csrf_post(
            client_a,
            "/api/v1/sales/order-items/",
            {
                "sales_order": str(so_b.id),
                "fulfillment_warehouse": str(wh_a.id),
                "line_no": 1,
                "variant": str(var.id),
                "uom": str(uom.id),
                "quantity": "1.000000",
                "uom_factor": "1.000000",
                "unit_price": "100.00",
            },
        )
        assert cross_br_line.status_code == 403

        # Forged client totals are ignored; server calculates base_qty=20 and line_total=250.00
        line_resp = _csrf_post(
            client_a,
            "/api/v1/sales/order-items/",
            {
                "sales_order": so_a_id,
                "fulfillment_warehouse": str(wh_a.id),
                "line_no": 1,
                "variant": str(var.id),
                "uom": str(uom.id),
                "quantity": "2.000000",
                "uom_factor": "10.000000",
                "unit_price": "150.00",
                "discount_amount": "50.00",
                "line_total": "0.01",
            },
        )
        assert line_resp.status_code == 201
        assert line_resp.json()["base_qty"] == "20.000000"
        assert line_resp.json()["line_total"] == "250.00"
        assert client_a.get(f"/api/v1/sales/orders/{so_a_id}/").json()["grand_total"] == "250.00"

        # PATCH without version fails 400; with version=1 succeeds
        assert _csrf_patch(client_a, f"/api/v1/sales/orders/{so_a_id}/", {"notes": "no ver"}).status_code == 400
        assert (
            _csrf_patch(
                client_a, f"/api/v1/sales/orders/{so_a_id}/", {"notes": "ok", "version": 1}
            ).status_code
            == 200
        )

        # Confirm order then confirm edits and new lines are blocked
        assert _csrf_post(client_a, f"/api/v1/sales/orders/{so_a_id}/confirm/", {}).status_code == 200
        assert (
            _csrf_patch(
                client_a, f"/api/v1/sales/orders/{so_a_id}/", {"notes": "tamper", "version": 2}
            ).status_code
            == 409
        )
        assert (
            _csrf_post(
                client_a,
                "/api/v1/sales/order-items/",
                {
                    "sales_order": so_a_id,
                    "fulfillment_warehouse": str(wh_a.id),
                    "line_no": 2,
                    "variant": str(var.id),
                    "uom": str(uom.id),
                    "quantity": "1.000000",
                    "uom_factor": "1.000000",
                    "unit_price": "10.00",
                },
            ).status_code
            == 409
        )

        # Aging SQL aggregation matches 1..30 day overdue bucket for as_of=2026-12-01 (16 days overdue)
        as_of = (date(2026, 11, 15) + timedelta(days=16)).isoformat()
        aging_resp = client_a.get(f"/api/v1/finance/reports/aging/?direction=AR&as_of={as_of}")
        assert aging_resp.status_code == 200
        assert aging_resp.json()["buckets"]["days_1_30"] == "500.00"
        assert aging_resp.json()["total_outstanding"] == "500.00"

        # Tenant B cannot see Tenant A's order
        client_b = APIClient(enforce_csrf_checks=True)
        assert (
            _csrf_post(
                client_b,
                "/api/v1/auth/login/",
                {"organization_slug": org_b.slug, "staff_username": "owner.b", "password": password},
            ).status_code
            == 200
        )
        assert client_b.get(f"/api/v1/sales/orders/{so_a_id}/").status_code == 404
        assert client_b.get("/api/v1/sales/orders/").json()["results"] == []


def test_live_pg_charges_cross_doc_and_worker_savepoint(
    django_db_blocker: object,
) -> None:
    assert MIGRATOR_DSN and RUNTIME_DSN
    tag = uuid4().hex[:8]
    password = "StrongLivePgPass123!"

    with _use_dsn(MIGRATOR_DSN, django_db_blocker):
        call_command("seed_rbac")
        owner = User.objects.create_user(
            email=f"ops.{tag}@example.invalid",
            password=password,
            display_name="Ops Owner",
            is_email_verified=True,
        )
        org = Organization.objects.create(
            slug=f"ops-{tag}",
            legal_name="Ops Traders",
            status=OrganizationStatus.ACTIVE,
            owner_user=owner,
        )
        with transaction.atomic():
            set_tenant_context(connections["default"], org.id)
            mem = Membership.objects.create(
                organization=org,
                user=owner,
                staff_username="ops.owner",
                status=MembershipStatus.ACTIVE,
            )
            br = Branch.objects.create(organization=org, code="BR1", name="Main")
            wh = Warehouse.objects.create(organization=org, branch=br, code="WH1", name="Main WH")
            cfg = ConfigurationVersion.objects.create(
                organization=org,
                number=1,
                config={"v": 1},
                checksum=compute_config_checksum({"v": 1}),
                status=ConfigVersionStatus.ACTIVE,
            )
            uom = UnitOfMeasure.objects.create(organization=org, code="NOS", label="Numbers")
            prod = Product.objects.create(organization=org, code="P1", name="Cement")
            var1 = ProductVariant.objects.create(organization=org, product=prod, sku="SKU-1", base_uom=uom)
            var2 = ProductVariant.objects.create(organization=org, product=prod, sku="SKU-2", base_uom=uom)
            cust = Customer.objects.create(organization=org, code="C1", name="Cust One")
            supp1 = Supplier.objects.create(organization=org, code="S1", name="Supp One")
            supp2 = Supplier.objects.create(organization=org, code="S2", name="Supp Two")
            so_draft = SalesOrder.objects.create(
                organization=org,
                branch=br,
                document_date=date(2026, 12, 1),
                configuration=cfg,
                created_by=mem,
                customer=cust,
            )
            SalesOrderItem.objects.create(
                organization=org,
                sales_order=so_draft,
                fulfillment_warehouse=wh,
                line_no=1,
                variant=var1,
                uom=uom,
                quantity=Decimal("2.000000"),
                uom_factor=Decimal("1.000000"),
                base_qty=Decimal("2.000000"),
                unit_price=Decimal("100.00"),
                taxable_amount=Decimal("200.00"),
                line_total=Decimal("200.00"),
            )
            po_draft = PurchaseOrder.objects.create(
                organization=org,
                branch=br,
                document_date=date(2026, 12, 1),
                configuration=cfg,
                created_by=mem,
                supplier=supp1,
                status="DRAFT",
            )
            po_app = PurchaseOrder.objects.create(
                organization=org,
                branch=br,
                document_date=date(2026, 12, 1),
                configuration=cfg,
                created_by=mem,
                supplier=supp1,
                status="APPROVED",
            )
            po_item_v1 = PurchaseOrderItem.objects.create(
                organization=org,
                purchase_order=po_app,
                destination_warehouse=wh,
                line_no=1,
                variant=var1,
                uom=uom,
                quantity=Decimal("5.000000"),
                uom_factor=Decimal("1.000000"),
                base_qty=Decimal("5.000000"),
                unit_price=Decimal("50.00"),
                taxable_amount=Decimal("250.00"),
                line_total=Decimal("250.00"),
            )
            po_supp2 = PurchaseOrder.objects.create(
                organization=org,
                branch=br,
                document_date=date(2026, 12, 1),
                configuration=cfg,
                created_by=mem,
                supplier=supp2,
                status="APPROVED",
            )
            po_item_supp2 = PurchaseOrderItem.objects.create(
                organization=org,
                purchase_order=po_supp2,
                destination_warehouse=wh,
                line_no=1,
                variant=var1,
                uom=uom,
                quantity=Decimal("5.000000"),
                uom_factor=Decimal("1.000000"),
                base_qty=Decimal("5.000000"),
                unit_price=Decimal("50.00"),
                taxable_amount=Decimal("250.00"),
                line_total=Decimal("250.00"),
            )
            grn_draft = GoodsReceipt.objects.create(
                organization=org,
                branch=br,
                document_date=date(2026, 12, 2),
                configuration=cfg,
                created_by=mem,
                purchase_order=po_app,
                warehouse=wh,
                status="DRAFT",
            )
            grn_item_draft = GoodsReceiptItem.objects.create(
                organization=org,
                goods_receipt=grn_draft,
                purchase_order_item=po_item_v1,
                variant=var1,
                line_no=1,
                accepted_base_qty=Decimal("5.000000"),
                recognized_unit_cost=Decimal("50.00"),
            )
            grn_posted_s2 = GoodsReceipt.objects.create(
                organization=org,
                branch=br,
                document_date=date(2026, 12, 2),
                configuration=cfg,
                created_by=mem,
                purchase_order=po_supp2,
                warehouse=wh,
                status="POSTED",
            )
            grn_item_s2 = GoodsReceiptItem.objects.create(
                organization=org,
                goods_receipt=grn_posted_s2,
                purchase_order_item=po_item_supp2,
                variant=var1,
                line_no=1,
                accepted_base_qty=Decimal("5.000000"),
                recognized_unit_cost=Decimal("50.00"),
            )
            grn_posted = GoodsReceipt.objects.create(
                organization=org,
                branch=br,
                document_date=date(2026, 12, 2),
                configuration=cfg,
                created_by=mem,
                purchase_order=po_app,
                warehouse=wh,
                status="POSTED",
            )
            grn_item_v1 = GoodsReceiptItem.objects.create(
                organization=org,
                goods_receipt=grn_posted,
                purchase_order_item=po_item_v1,
                variant=var1,
                line_no=1,
                accepted_base_qty=Decimal("5.000000"),
                recognized_unit_cost=Decimal("50.00"),
            )
            bill = SupplierBill.objects.create(
                organization=org,
                branch=br,
                document_date=date(2026, 12, 3),
                due_date=date(2026, 12, 18),
                supplier_invoice_number=f"INV-{tag}",
                supplier_invoice_date=date(2026, 12, 3),
                configuration=cfg,
                created_by=mem,
                supplier=supp1,
                purchase_order=po_app,
            )
            bill_item_v1 = SupplierBillItem.objects.create(
                organization=org,
                supplier_bill=bill,
                purchase_order_item=po_item_v1,
                line_no=1,
                variant=var1,
                uom=uom,
                quantity=Decimal("4.000000"),
                uom_factor=Decimal("1.000000"),
                base_qty=Decimal("4.000000"),
                unit_price=Decimal("55.00"),
                taxable_amount=Decimal("220.00"),
                line_total=Decimal("220.00"),
            )
            bill_item_v2 = SupplierBillItem.objects.create(
                organization=org,
                supplier_bill=bill,
                line_no=2,
                variant=var2,
                uom=uom,
                quantity=Decimal("2.000000"),
                uom_factor=Decimal("1.000000"),
                base_qty=Decimal("2.000000"),
                unit_price=Decimal("55.00"),
                taxable_amount=Decimal("110.00"),
                line_total=Decimal("110.00"),
            )
            DurableJob.objects.create(
                organization=org,
                job_type="sql_boom",
                payload={},
                status=DurableJobStatus.PENDING,
                attempts=0,
                max_attempts=3,
                next_run_at=timezone.now() - timedelta(minutes=1),
            )
            DurableJob.objects.create(
                organization=org,
                job_type="noop",
                payload={},
                status=DurableJobStatus.LEASED,
                attempts=3,
                max_attempts=3,
                next_run_at=timezone.now() - timedelta(minutes=5),
                lease_until=timezone.now() - timedelta(minutes=1),
                lease_owner="crashed-worker",
            )
        call_command("seed_rbac", organization_slug=org.slug)

    with (
        _use_dsn(RUNTIME_DSN, django_db_blocker),
        override_settings(
            CACHES={
                "default": {
                    "BACKEND": "django.core.cache.backends.db.DatabaseCache",
                    "LOCATION": "django_cache",
                }
            }
        ),
    ):
        client = APIClient(enforce_csrf_checks=True)
        login_resp = _csrf_post(
            client,
            "/api/v1/auth/login/",
            {"organization_slug": org.slug, "staff_username": "ops.owner", "password": password},
        )
        assert login_resp.status_code == 200

        charge_resp = _csrf_post(
            client,
            "/api/v1/finance/document-charges/",
            {"sales_order": str(so_draft.id), "charge_code": "FREIGHT", "amount": "150.00"},
        )
        assert charge_resp.status_code == 201
        so_data = client.get(f"/api/v1/sales/orders/{so_draft.id}/").json()
        assert so_data["grand_total"] == "350.00"

        line_resp = _csrf_post(
            client,
            "/api/v1/sales/order-items/",
            {
                "sales_order": str(so_draft.id),
                "fulfillment_warehouse": str(wh.id),
                "line_no": 2,
                "variant": str(var1.id),
                "uom": str(uom.id),
                "quantity": "2.000000",
                "uom_factor": "1.000000",
                "unit_price": "100.00",
            },
        )
        assert line_resp.status_code == 201
        so_after_line = client.get(f"/api/v1/sales/orders/{so_draft.id}/").json()
        assert so_after_line["grand_total"] == "550.00"

        assert (
            _csrf_post(
                client,
                "/api/v1/procurement/goods-receipts/",
                {
                    "branch": str(br.id),
                    "document_date": "2026-12-03",
                    "configuration": str(cfg.id),
                    "purchase_order": str(po_draft.id),
                    "warehouse": str(wh.id),
                },
            ).status_code
            == 409
        )
        assert (
            _csrf_post(
                client,
                "/api/v1/sales/deliveries/",
                {
                    "branch": str(br.id),
                    "document_date": "2026-12-03",
                    "configuration": str(cfg.id),
                    "sales_order": str(so_draft.id),
                    "warehouse": str(wh.id),
                },
            ).status_code
            == 409
        )

        assert (
            _csrf_post(
                client,
                "/api/v1/finance/bill-matches/",
                {
                    "supplier_bill_item": str(bill_item_v1.id),
                    "goods_receipt_item": str(grn_item_draft.id),
                    "matched_base_qty": "2.000000",
                },
            ).status_code
            == 409
        )
        assert (
            _csrf_post(
                client,
                "/api/v1/finance/bill-matches/",
                {
                    "supplier_bill_item": str(bill_item_v1.id),
                    "goods_receipt_item": str(grn_item_s2.id),
                    "matched_base_qty": "2.000000",
                },
            ).status_code
            == 400
        )
        assert (
            _csrf_post(
                client,
                "/api/v1/finance/bill-matches/",
                {
                    "supplier_bill_item": str(bill_item_v2.id),
                    "goods_receipt_item": str(grn_item_v1.id),
                    "matched_base_qty": "2.000000",
                },
            ).status_code
            == 400
        )
        ok_match = _csrf_post(
            client,
            "/api/v1/finance/bill-matches/",
            {
                "supplier_bill_item": str(bill_item_v1.id),
                "goods_receipt_item": str(grn_item_v1.id),
                "matched_base_qty": "2.000000",
                "recognized_receipt_value": "0.00",
                "billed_net_value": "0.00",
            },
        )
        assert ok_match.status_code == 201
        assert ok_match.json()["recognized_receipt_value"] == "100.00"
        assert ok_match.json()["billed_net_value"] == "110.00"
        assert ok_match.json()["variance_amount"] == "10.00"

        def _bad_sql(_job: DurableJob) -> None:
            with connections["default"].cursor() as cur:
                cur.execute("SELECT * FROM missing_worker_probe_table")

        with transaction.atomic():
            set_tenant_context(connections["default"], org.id)
            sql_job = DurableJob.objects.get(organization=org, job_type="sql_boom")
            sql_job.attempts = 1
            outcome = process_claimed_job(sql_job, {"sql_boom": _bad_sql})
            assert outcome == DurableJobStatus.PENDING
            assert sql_job.last_error_code == "ProgrammingError"

        call_command("run_worker_once", organization_id=str(org.id), limit=10)
        with transaction.atomic():
            set_tenant_context(connections["default"], org.id)
            stalled = DurableJob.objects.get(organization=org, job_type="noop")
            assert stalled.status == DurableJobStatus.FAILED
            assert stalled.last_error_code == "lease_exceeded"
