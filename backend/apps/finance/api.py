# api.py - Exposes tenant-scoped accounts, fiscal periods, journals, billing, and settlement APIs.
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any
from uuid import UUID

from django.db import IntegrityError
from django.db.models import Q, Sum
from django.db.models.functions import Coalesce
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import permissions, serializers, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.services import record_audit_event
from apps.finance.models import (
    Account,
    AccountMapping,
    AccountType,
    BillMatch,
    CreditNote,
    CreditNoteItem,
    DocumentCharge,
    FiscalPeriod,
    FiscalYear,
    Invoice,
    InvoiceItem,
    JournalEntry,
    JournalEntryLine,
    JournalStatus,
    OpenItem,
    OpenItemAdjustment,
    Payment,
    PaymentAllocation,
    PaymentDirection,
    PurchaseDebitNote,
    PurchaseDebitNoteItem,
    SupplierBill,
    SupplierBillItem,
)
from apps.finance.services import compute_bill_match_variance
from apps.procurement.models import GoodsReceiptItem, PurchaseOrder
from apps.sales.models import SalesOrder
from common.api.doc_lines import (
    create_financial_doc_line,
    create_note_doc_line,
    lock_draft_parent,
    recalculate_financial_header,
)
from common.api.errors import (
    ConflictError,
    ErrorEnvelopeSerializer,
    NotFoundError,
    ValidationAppError,
)
from common.api.tenant_views import (
    TenantContext,
    TenantDetailView,
    TenantListCreateView,
    TenantReadOnlyListView,
    _assert_scoped_permission,
    _handle_integrity_error,
    _matching_scope_sets,
    tenant_request_scope,
)


class AccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = Account
        fields = ("id", "code", "name", "account_type", "parent", "posting_allowed", "is_active", "control_kind")
        read_only_fields = ("id",)


class FiscalYearSerializer(serializers.ModelSerializer):
    class Meta:
        model = FiscalYear
        fields = ("id", "name", "start_date", "end_date", "status")
        read_only_fields = ("id",)


class FiscalPeriodSerializer(serializers.ModelSerializer):
    class Meta:
        model = FiscalPeriod
        fields = ("id", "fiscal_year", "period_name", "start_date", "end_date", "status", "closed_at")
        read_only_fields = ("id", "status", "closed_at")


class AccountMappingSerializer(serializers.ModelSerializer):
    class Meta:
        model = AccountMapping
        fields = ("id", "configuration", "purpose", "account", "category", "branch")
        read_only_fields = ("id",)


class JournalEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = JournalEntry
        fields = (
            "id",
            "branch",
            "number",
            "fiscal_period",
            "posting_id",
            "entry_date",
            "posted_at",
            "currency",
            "description",
            "status",
            "reversal_of",
        )
        read_only_fields = fields


class InvoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Invoice
        fields = (
            "id",
            "branch",
            "number",
            "document_date",
            "due_date",
            "status",
            "currency",
            "configuration",
            "customer",
            "sales_order",
            "subtotal",
            "discount_total",
            "freight_total",
            "taxable_total",
            "tax_total",
            "round_off",
            "grand_total",
            "posting",
            "posted_at",
            "notes",
            "version",
        )
        read_only_fields = (
            "id",
            "status",
            "subtotal",
            "discount_total",
            "freight_total",
            "taxable_total",
            "tax_total",
            "round_off",
            "grand_total",
            "posting",
            "posted_at",
            "version",
        )


class SupplierBillSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupplierBill
        fields = (
            "id",
            "branch",
            "number",
            "document_date",
            "supplier_invoice_number",
            "supplier_invoice_date",
            "supplier_fiscal_year",
            "due_date",
            "status",
            "currency",
            "configuration",
            "supplier",
            "purchase_order",
            "subtotal",
            "discount_total",
            "freight_total",
            "taxable_total",
            "tax_total",
            "round_off",
            "grand_total",
            "posting",
            "notes",
            "version",
        )
        read_only_fields = (
            "id",
            "status",
            "subtotal",
            "discount_total",
            "freight_total",
            "taxable_total",
            "tax_total",
            "round_off",
            "grand_total",
            "posting",
            "version",
        )


class BillMatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = BillMatch
        fields = (
            "id",
            "supplier_bill_item",
            "goods_receipt_item",
            "matched_base_qty",
            "recognized_receipt_value",
            "billed_net_value",
            "variance_amount",
        )
        read_only_fields = ("id", "recognized_receipt_value", "billed_net_value", "variance_amount")


class CreditNoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = CreditNote
        fields = (
            "id",
            "branch",
            "number",
            "document_date",
            "status",
            "currency",
            "configuration",
            "customer",
            "invoice",
            "sales_return",
            "reason",
            "grand_total",
            "posting",
            "version",
        )
        read_only_fields = ("id", "status", "grand_total", "posting", "version")


class PurchaseDebitNoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseDebitNote
        fields = (
            "id",
            "branch",
            "number",
            "document_date",
            "status",
            "currency",
            "configuration",
            "supplier",
            "supplier_bill",
            "purchase_return",
            "reason",
            "grand_total",
            "posting",
            "version",
        )
        read_only_fields = ("id", "status", "grand_total", "posting", "version")


class OpenItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OpenItem
        fields = (
            "id",
            "direction",
            "invoice",
            "supplier_bill",
            "customer",
            "supplier",
            "currency",
            "original_amount",
            "outstanding_amount",
            "issue_date",
            "due_date",
            "status",
        )
        read_only_fields = fields


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = (
            "id",
            "branch",
            "number",
            "document_date",
            "value_date",
            "status",
            "currency",
            "configuration",
            "direction",
            "customer",
            "supplier",
            "cash_bank_account",
            "amount",
            "payment_method",
            "external_ref",
            "posting",
            "version",
        )
        read_only_fields = ("id", "status", "posting", "version")

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        amount = attrs.get("amount", getattr(self.instance, "amount", None))
        if amount is not None and amount <= 0:
            raise serializers.ValidationError({"amount": "Payment amount must be positive."})
        direction = attrs.get("direction", getattr(self.instance, "direction", None))
        customer = attrs.get("customer", getattr(self.instance, "customer", None))
        supplier = attrs.get("supplier", getattr(self.instance, "supplier", None))
        if bool(customer) == bool(supplier):
            raise serializers.ValidationError("Provide exactly one of customer or supplier.")
        if direction == PaymentDirection.INBOUND and customer is None:
            raise serializers.ValidationError({"customer": "Inbound payment requires a customer."})
        if direction == PaymentDirection.OUTBOUND and supplier is None:
            raise serializers.ValidationError({"supplier": "Outbound payment requires a supplier."})
        account = attrs.get("cash_bank_account", getattr(self.instance, "cash_bank_account", None))
        if account is not None and (account.account_type != AccountType.ASSET or not account.posting_allowed):
            raise serializers.ValidationError(
                {"cash_bank_account": "Cash/bank account must be a postable ASSET account."}
            )
        return attrs


class PaymentAllocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentAllocation
        fields = ("id", "payment", "open_item", "amount", "allocation_date", "action", "reversal_of", "posting")
        read_only_fields = fields


class AllocatePaymentSerializer(serializers.Serializer):
    payment_id = serializers.UUIDField()
    open_item_id = serializers.UUIDField()
    amount = serializers.DecimalField(max_digits=20, decimal_places=2)
    allocation_date = serializers.DateField()


class OpenItemAdjustmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = OpenItemAdjustment
        fields = (
            "id",
            "open_item",
            "credit_note",
            "debit_note",
            "reversal_of",
            "action",
            "amount",
            "effective_date",
            "posting",
        )
        read_only_fields = fields


class DocumentChargeSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentCharge
        fields = (
            "id",
            "sales_order",
            "purchase_order",
            "invoice",
            "supplier_bill",
            "charge_code",
            "amount",
            "tax_code",
            "tax_amount",
            "allocation_snapshot",
        )
        read_only_fields = ("id", "tax_amount")

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        parents = [
            attrs.get(field)
            for field in ("sales_order", "purchase_order", "invoice", "supplier_bill")
        ]
        if sum(item is not None for item in parents) != 1:
            raise serializers.ValidationError(
                "Provide exactly one parent document (sales_order, purchase_order, invoice, or supplier_bill)."
            )
        if attrs.get("amount", Decimal("0.00")) < 0:
            raise serializers.ValidationError({"amount": "Charge amount must be non-negative."})
        return attrs


class AccountListCreateView(TenantListCreateView):
    model = Account
    serializer_class = AccountSerializer
    read_permission = "finance.account.read"
    write_permission = "finance.account.manage"
    ordering = ("code", "id")


class FiscalYearListCreateView(TenantListCreateView):
    model = FiscalYear
    serializer_class = FiscalYearSerializer
    read_permission = "finance.period.read"
    write_permission = "finance.period.manage"
    ordering = ("-start_date", "id")


class FiscalPeriodListCreateView(TenantListCreateView):
    model = FiscalPeriod
    serializer_class = FiscalPeriodSerializer
    read_permission = "finance.period.read"
    write_permission = "finance.period.manage"
    ordering = ("-start_date", "id")


class AccountMappingListCreateView(TenantListCreateView):
    model = AccountMapping
    serializer_class = AccountMappingSerializer
    read_permission = "finance.mapping.read"
    write_permission = "finance.mapping.manage"


class JournalEntryListView(TenantReadOnlyListView):
    model = JournalEntry
    serializer_class = JournalEntrySerializer
    read_permission = "finance.journal.read"
    ordering = ("-entry_date", "-posted_at", "id")
    scope_branch_field = "branch"


class InvoiceListCreateView(TenantListCreateView):
    model = Invoice
    serializer_class = InvoiceSerializer
    read_permission = "finance.invoice.read"
    write_permission = "finance.invoice.manage"
    scope_branch_field = "branch"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        data = serializer.validated_data
        sales_order = data.get("sales_order")
        if sales_order is not None:
            so = (
                SalesOrder.objects.select_for_update()
                .filter(organization_id=ctx.organization_id, pk=sales_order.id)
                .first()
            )
            if so is None:
                raise NotFoundError("Sales order not found.")
            if so.customer_id != data["customer"].id:
                raise ValidationAppError(
                    "Invoice customer must match linked sales order customer.",
                    field_errors={"customer": ["Must match linked sales_order customer."]},
                )
            if so.status not in ("CONFIRMED", "PARTIAL", "FULFILLED"):
                raise ConflictError(
                    f"Invoice requires CONFIRMED sales order (got {so.status}).",
                    error_code="invalid_document_state",
                )
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class InvoiceDetailView(TenantDetailView):
    model = Invoice
    serializer_class = InvoiceSerializer
    read_permission = "finance.invoice.read"
    write_permission = "finance.invoice.manage"
    editable_statuses = ("DRAFT",)
    scope_branch_field = "branch"


class SupplierBillListCreateView(TenantListCreateView):
    model = SupplierBill
    serializer_class = SupplierBillSerializer
    read_permission = "finance.bill.read"
    write_permission = "finance.bill.manage"
    scope_branch_field = "branch"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        data = serializer.validated_data
        po_ref = data.get("purchase_order")
        if po_ref is not None:
            po = (
                PurchaseOrder.objects.select_for_update()
                .filter(organization_id=ctx.organization_id, pk=po_ref.id)
                .first()
            )
            if po is None:
                raise NotFoundError("Purchase order not found.")
            if po.supplier_id != data["supplier"].id:
                raise ValidationAppError(
                    "Supplier bill supplier must match linked purchase order supplier.",
                    field_errors={"supplier": ["Must match linked purchase_order supplier."]},
                )
            if po.status not in ("APPROVED", "PARTIAL", "RECEIVED"):
                raise ConflictError(
                    f"Supplier bill requires APPROVED purchase order (got {po.status}).",
                    error_code="invalid_document_state",
                )
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class SupplierBillDetailView(TenantDetailView):
    model = SupplierBill
    serializer_class = SupplierBillSerializer
    read_permission = "finance.bill.read"
    write_permission = "finance.bill.manage"
    editable_statuses = ("DRAFT",)
    scope_branch_field = "branch"


class BillMatchListCreateView(TenantListCreateView):
    model = BillMatch
    serializer_class = BillMatchSerializer
    read_permission = "finance.bill.read"
    write_permission = "finance.bill.match"
    scope_branch_field = "supplier_bill_item__supplier_bill__branch"
    scope_warehouse_field = "goods_receipt_item__goods_receipt__warehouse"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        data = serializer.validated_data
        bill_item = (
            SupplierBillItem.objects.select_for_update()
            .select_related("supplier_bill")
            .filter(organization_id=ctx.organization_id, pk=data["supplier_bill_item"].id)
            .first()
        )
        grn_item = (
            GoodsReceiptItem.objects.select_for_update()
            .select_related("goods_receipt", "goods_receipt__purchase_order")
            .filter(organization_id=ctx.organization_id, pk=data["goods_receipt_item"].id)
            .first()
        )
        if bill_item is None or grn_item is None:
            raise NotFoundError("Bill item or goods receipt item not found.")
        lock_draft_parent(
            SupplierBill,
            organization_id=ctx.organization_id,
            parent_id=bill_item.supplier_bill_id,
            label="supplier bill",
        )
        if grn_item.goods_receipt.status != "POSTED":
            raise ConflictError(
                f"Bill match requires a POSTED goods receipt (got {grn_item.goods_receipt.status}).",
                error_code="invalid_document_state",
            )
        if bill_item.supplier_bill.supplier_id != grn_item.goods_receipt.purchase_order.supplier_id:
            raise ValidationAppError(
                "Supplier bill and goods receipt belong to different suppliers.",
                field_errors={"goods_receipt_item": ["Supplier mismatch between bill and receipt."]},
            )
        if bill_item.variant_id != grn_item.variant_id:
            raise ValidationAppError(
                "Supplier bill item variant does not match goods receipt item variant.",
                field_errors={"goods_receipt_item": ["Variant mismatch between bill and receipt."]},
            )
        matched_qty = data["matched_base_qty"]
        if matched_qty <= 0:
            raise ValidationAppError("matched_base_qty must be positive.")
        prior_bill = (
            BillMatch.objects.filter(
                organization_id=ctx.organization_id, supplier_bill_item_id=bill_item.id
            ).aggregate(total=Sum("matched_base_qty"))["total"]
            or Decimal("0.000000")
        )
        prior_grn = (
            BillMatch.objects.filter(
                organization_id=ctx.organization_id, goods_receipt_item_id=grn_item.id
            ).aggregate(total=Sum("matched_base_qty"))["total"]
            or Decimal("0.000000")
        )
        if prior_bill + matched_qty > bill_item.base_qty:
            raise ConflictError("Matched quantity exceeds supplier bill line quantity.")
        if prior_grn + matched_qty > grn_item.accepted_base_qty:
            raise ConflictError("Matched quantity exceeds goods receipt accepted quantity.")
        recognized_receipt_value = (grn_item.recognized_unit_cost * matched_qty).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        billed_net_value = (bill_item.taxable_amount * matched_qty / bill_item.base_qty).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        try:
            variance = compute_bill_match_variance(
                recognized_receipt_value=recognized_receipt_value,
                billed_net_value=billed_net_value,
            )
        except (TypeError, ValueError) as exc:
            raise ValidationAppError(str(exc)) from exc
        return serializer.save(
            organization_id=ctx.organization_id,
            recognized_receipt_value=recognized_receipt_value,
            billed_net_value=billed_net_value,
            variance_amount=variance,
        )


class CreditNoteListCreateView(TenantListCreateView):
    model = CreditNote
    serializer_class = CreditNoteSerializer
    read_permission = "finance.credit_note.read"
    write_permission = "finance.credit_note.manage"
    scope_branch_field = "branch"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        data = serializer.validated_data
        invoice = (
            Invoice.objects.select_for_update()
            .filter(organization_id=ctx.organization_id, pk=data["invoice"].id)
            .first()
        )
        if invoice is None:
            raise NotFoundError("Invoice not found.")
        if invoice.customer_id != data["customer"].id:
            raise ValidationAppError(
                "Credit note customer must match linked invoice customer.",
                field_errors={"customer": ["Must match linked invoice customer."]},
            )
        if invoice.status not in ("POSTED", "CREDITED"):
            raise ConflictError(
                f"Credit note requires POSTED or CREDITED invoice (got {invoice.status}).",
                error_code="invalid_document_state",
            )
        sales_return = data.get("sales_return")
        if sales_return is not None and sales_return.customer_id != data["customer"].id:
            raise ValidationAppError(
                "Sales return customer must match credit note customer.",
                field_errors={"sales_return": ["Customer mismatch with sales_return."]},
            )
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class PurchaseDebitNoteListCreateView(TenantListCreateView):
    model = PurchaseDebitNote
    serializer_class = PurchaseDebitNoteSerializer
    read_permission = "finance.debit_note.read"
    write_permission = "finance.debit_note.manage"
    scope_branch_field = "branch"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        data = serializer.validated_data
        bill = (
            SupplierBill.objects.select_for_update()
            .filter(organization_id=ctx.organization_id, pk=data["supplier_bill"].id)
            .first()
        )
        if bill is None:
            raise NotFoundError("Supplier bill not found.")
        if bill.supplier_id != data["supplier"].id:
            raise ValidationAppError(
                "Purchase debit note supplier must match linked supplier bill supplier.",
                field_errors={"supplier": ["Must match linked supplier_bill supplier."]},
            )
        if bill.status != "POSTED":
            raise ConflictError(
                f"Purchase debit note requires a POSTED supplier bill (got {bill.status}).",
                error_code="invalid_document_state",
            )
        purchase_return = data.get("purchase_return")
        if purchase_return is not None and purchase_return.supplier_id != data["supplier"].id:
            raise ValidationAppError(
                "Purchase return supplier must match debit note supplier.",
                field_errors={"purchase_return": ["Supplier mismatch with purchase_return."]},
            )
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class OpenItemListView(TenantReadOnlyListView):
    model = OpenItem
    serializer_class = OpenItemSerializer
    read_permission = "finance.open_item.read"
    ordering = ("due_date", "id")

    def get_queryset(self, ctx: TenantContext) -> Any:
        qs = super().get_queryset(ctx)
        direction = self.request.query_params.get("direction")
        if direction in ("AR", "AP"):
            qs = qs.filter(direction=direction)
        return qs


class PaymentListCreateView(TenantListCreateView):
    model = Payment
    serializer_class = PaymentSerializer
    read_permission = "finance.payment.read"
    write_permission = "finance.payment.manage"
    scope_branch_field = "branch"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class PaymentAllocationListView(TenantReadOnlyListView):
    model = PaymentAllocation
    serializer_class = PaymentAllocationSerializer
    read_permission = "finance.payment.read"


class OpenItemAdjustmentListView(TenantReadOnlyListView):
    model = OpenItemAdjustment
    serializer_class = OpenItemAdjustmentSerializer
    read_permission = "finance.open_item.read"


class DocumentChargeListCreateView(TenantListCreateView):
    model = DocumentCharge
    serializer_class = DocumentChargeSerializer
    read_permission = "finance.charge.read"
    write_permission = "finance.charge.manage"

    def get_queryset(self, ctx: TenantContext) -> Any:
        qs = self.model.objects.filter(organization_id=ctx.organization_id).order_by(*self.ordering)
        has_org, branch_ids, _ = _matching_scope_sets(ctx.grants, self.read_permission or "")
        if has_org:
            return qs
        if not branch_ids:
            return qs.none()
        return qs.filter(
            Q(sales_order__branch_id__in=branch_ids)
            | Q(purchase_order__branch_id__in=branch_ids)
            | Q(invoice__branch_id__in=branch_ids)
            | Q(supplier_bill__branch_id__in=branch_ids)
        )

    def get(self, request: Request) -> Response:
        with tenant_request_scope(
            request, permission_code=self.read_permission, allow_location_scoped=True
        ) as ctx:
            from common.api.tenant_views import bounded_list_response

            return bounded_list_response(request, self.get_queryset(ctx), self.serializer_class)

    def post(self, request: Request) -> Response:
        with tenant_request_scope(
            request, permission_code=self.write_permission, allow_location_scoped=True
        ) as ctx:
            serializer = self.serializer_class(data=request.data)
            serializer.is_valid(raise_exception=True)
            data = serializer.validated_data
            parent_specs = (
                ("sales_order", SalesOrder, "sales order"),
                ("purchase_order", PurchaseOrder, "purchase order"),
                ("invoice", Invoice, "invoice"),
                ("supplier_bill", SupplierBill, "supplier bill"),
            )
            parent = None
            for field_name, model_cls, label in parent_specs:
                if data.get(field_name) is not None:
                    parent = lock_draft_parent(
                        model_cls,
                        organization_id=ctx.organization_id,
                        parent_id=data[field_name].id,
                        label=label,
                    )
                    break
            assert parent is not None
            _assert_scoped_permission(ctx, self.write_permission, branch_id=parent.branch_id)
            try:
                instance = serializer.save(organization_id=ctx.organization_id, tax_amount=Decimal("0.00"))
            except IntegrityError as exc:
                _handle_integrity_error(exc)
            parent.freight_total = (
                parent.document_charges.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
            )
            recalculate_financial_header(parent, parent.items.all())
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
class AllocatePaymentView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @extend_schema(
        request=AllocatePaymentSerializer,
        responses={201: PaymentAllocationSerializer, 409: ErrorEnvelopeSerializer},
    )
    def post(self, request: Request) -> Response:
        idem_key_raw = request.headers.get("Idempotency-Key", "").strip()
        if not idem_key_raw:
            raise ValidationAppError("Idempotency-Key header is required.")
        if len(idem_key_raw) > 150:
            raise ValidationAppError("Idempotency-Key must be at most 150 characters.")
        with tenant_request_scope(request, permission_code="finance.payment.allocate"):
            serializer = AllocatePaymentSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            raise ConflictError(
                "Payment allocation requires approved M0-003 CA accounting policy and GL posting integration.",
                error_code="policy_approval_required",
            )


@method_decorator(csrf_protect, name="dispatch")
class PolicyGatedInvoicePostView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @extend_schema(request=None, responses={409: ErrorEnvelopeSerializer})
    def post(self, request: Request, pk: UUID) -> Response:
        with tenant_request_scope(request, permission_code="finance.invoice.post") as ctx:
            if not Invoice.objects.filter(organization_id=ctx.organization_id, pk=pk).exists():
                raise NotFoundError()
            raise ConflictError(
                "Invoice posting requires approved M0-003 CA accounting policy and account mappings.",
                error_code="policy_approval_required",
            )


class InvoiceItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = InvoiceItem
        fields = ("id", "invoice", "delivery_item", "sales_order_item", "line_no", "variant", "description", "uom", "quantity", "uom_factor", "base_qty", "unit_price", "discount_amount", "taxable_amount", "tax_amount", "line_total")
        read_only_fields = ("id", "base_qty", "taxable_amount", "tax_amount", "line_total")


class SupplierBillItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupplierBillItem
        fields = ("id", "supplier_bill", "purchase_order_item", "account", "line_no", "variant", "description", "uom", "quantity", "uom_factor", "base_qty", "unit_price", "discount_amount", "taxable_amount", "tax_amount", "line_total")
        read_only_fields = ("id", "base_qty", "taxable_amount", "tax_amount", "line_total")


class CreditNoteItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = CreditNoteItem
        fields = ("id", "credit_note", "invoice_item", "sales_return_item", "line_no", "base_qty", "net_amount", "tax_amount", "gross_amount")
        read_only_fields = ("id", "tax_amount", "gross_amount")


class PurchaseDebitNoteItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseDebitNoteItem
        fields = ("id", "debit_note", "supplier_bill_item", "purchase_return_item", "line_no", "base_qty", "net_amount", "tax_amount", "gross_amount")
        read_only_fields = ("id", "tax_amount", "gross_amount")


class InvoiceItemListCreateView(TenantListCreateView):
    model = InvoiceItem
    serializer_class = InvoiceItemSerializer
    read_permission = "finance.invoice.read"
    write_permission = "finance.invoice.manage"
    ordering = ("invoice_id", "line_no", "id")
    scope_branch_field = "invoice__branch"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return create_financial_doc_line(
            serializer,
            organization_id=ctx.organization_id,
            header_model=Invoice,
            parent_field="invoice",
            label="invoice",
        )


class SupplierBillItemListCreateView(TenantListCreateView):
    model = SupplierBillItem
    serializer_class = SupplierBillItemSerializer
    read_permission = "finance.bill.read"
    write_permission = "finance.bill.manage"
    ordering = ("supplier_bill_id", "line_no", "id")
    scope_branch_field = "supplier_bill__branch"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return create_financial_doc_line(
            serializer,
            organization_id=ctx.organization_id,
            header_model=SupplierBill,
            parent_field="supplier_bill",
            label="supplier bill",
        )


class CreditNoteItemListCreateView(TenantListCreateView):
    model = CreditNoteItem
    serializer_class = CreditNoteItemSerializer
    read_permission = "finance.credit_note.read"
    write_permission = "finance.credit_note.manage"
    ordering = ("credit_note_id", "line_no", "id")
    scope_branch_field = "credit_note__branch"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        data = serializer.validated_data
        if data["invoice_item"].invoice_id != data["credit_note"].invoice_id:
            raise ValidationAppError(
                "Invoice item does not belong to the credit note's invoice.",
                field_errors={"invoice_item": ["Must belong to credit_note.invoice."]},
            )
        return create_note_doc_line(
            serializer,
            organization_id=ctx.organization_id,
            header_model=CreditNote,
            parent_field="credit_note",
            label="credit note",
        )


class PurchaseDebitNoteItemListCreateView(TenantListCreateView):
    model = PurchaseDebitNoteItem
    serializer_class = PurchaseDebitNoteItemSerializer
    read_permission = "finance.debit_note.read"
    write_permission = "finance.debit_note.manage"
    ordering = ("debit_note_id", "line_no", "id")
    scope_branch_field = "debit_note__branch"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        data = serializer.validated_data
        if data["supplier_bill_item"].supplier_bill_id != data["debit_note"].supplier_bill_id:
            raise ValidationAppError(
                "Supplier bill item does not belong to the debit note's supplier bill.",
                field_errors={"supplier_bill_item": ["Must belong to debit_note.supplier_bill."]},
            )
        return create_note_doc_line(
            serializer,
            organization_id=ctx.organization_id,
            header_model=PurchaseDebitNote,
            parent_field="debit_note",
            label="purchase debit note",
        )


class AgingReportView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @extend_schema(
        parameters=[
            OpenApiParameter(name="direction", type=str, enum=["AR", "AP"], required=False),
            OpenApiParameter(name="as_of", type=str, required=False),
        ],
        responses={
            200: inline_serializer(
                name="AgingReportResponse",
                fields={
                    "direction": serializers.CharField(),
                    "as_of": serializers.DateField(),
                    "buckets": inline_serializer(
                        name="AgingBuckets",
                        fields={
                            "current": serializers.CharField(),
                            "days_1_30": serializers.CharField(),
                            "days_31_60": serializers.CharField(),
                            "days_61_90": serializers.CharField(),
                            "days_90_plus": serializers.CharField(),
                        },
                    ),
                    "total_outstanding": serializers.CharField(),
                },
            )
        },
    )
    def get(self, request: Request) -> Response:
        direction = request.query_params.get("direction", "AR")
        if direction not in ("AR", "AP"):
            raise ValidationAppError("direction must be AR or AP.")
        raw_as_of = request.query_params.get("as_of")
        try:
            as_of = date.fromisoformat(raw_as_of) if raw_as_of else date.today()
        except ValueError as exc:
            raise ValidationAppError("as_of must be YYYY-MM-DD.") from exc
        with tenant_request_scope(request, permission_code="finance.report.read") as ctx:
            d30 = as_of - timedelta(days=30)
            d60 = as_of - timedelta(days=60)
            d90 = as_of - timedelta(days=90)
            zero = Decimal("0.00")
            agg = OpenItem.objects.filter(
                organization_id=ctx.organization_id,
                direction=direction,
                outstanding_amount__gt=0,
            ).aggregate(
                current=Coalesce(Sum("outstanding_amount", filter=Q(due_date__gte=as_of)), zero),
                days_1_30=Coalesce(Sum("outstanding_amount", filter=Q(due_date__lt=as_of, due_date__gte=d30)), zero),
                days_31_60=Coalesce(Sum("outstanding_amount", filter=Q(due_date__lt=d30, due_date__gte=d60)), zero),
                days_61_90=Coalesce(Sum("outstanding_amount", filter=Q(due_date__lt=d60, due_date__gte=d90)), zero),
                days_90_plus=Coalesce(Sum("outstanding_amount", filter=Q(due_date__lt=d90)), zero),
            )
            buckets = {
                "current": agg["current"],
                "days_1_30": agg["days_1_30"],
                "days_31_60": agg["days_31_60"],
                "days_61_90": agg["days_61_90"],
                "days_90_plus": agg["days_90_plus"],
            }
            total = sum(buckets.values(), zero)
            return Response(
                {
                    "direction": direction,
                    "as_of": as_of.isoformat(),
                    "buckets": {k: str(v) for k, v in buckets.items()},
                    "total_outstanding": str(total),
                },
                status=status.HTTP_200_OK,
            )


class TrialBalanceReportView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @extend_schema(
        responses={
            200: inline_serializer(
                name="TrialBalanceResponse",
                fields={
                    "accounts": inline_serializer(
                        name="TrialBalanceRow",
                        many=True,
                        fields={
                            "account_code": serializers.CharField(),
                            "account_name": serializers.CharField(),
                            "account_type": serializers.CharField(),
                            "debit": serializers.CharField(),
                            "credit": serializers.CharField(),
                            "net": serializers.CharField(),
                        },
                    ),
                    "total_debit": serializers.CharField(),
                    "total_credit": serializers.CharField(),
                    "balanced": serializers.BooleanField(),
                },
            )
        }
    )
    def get(self, request: Request) -> Response:
        with tenant_request_scope(request, permission_code="finance.report.read") as ctx:
            rows = (
                JournalEntryLine.objects.filter(
                    organization_id=ctx.organization_id,
                    journal_entry__status=JournalStatus.POSTED,
                )
                .values("account__code", "account__name", "account__account_type")
                .annotate(total_debit=Sum("debit"), total_credit=Sum("credit"))
                .order_by("account__code")
            )
            results = []
            grand_dr = Decimal("0.00")
            grand_cr = Decimal("0.00")
            for row in rows:
                dr = row["total_debit"] or Decimal("0.00")
                cr = row["total_credit"] or Decimal("0.00")
                grand_dr += dr
                grand_cr += cr
                results.append(
                    {
                        "account_code": row["account__code"],
                        "account_name": row["account__name"],
                        "account_type": row["account__account_type"],
                        "debit": str(dr),
                        "credit": str(cr),
                        "net": str(dr - cr),
                    }
                )
            return Response(
                {
                    "accounts": results,
                    "total_debit": str(grand_dr),
                    "total_credit": str(grand_cr),
                    "balanced": grand_dr == grand_cr,
                },
                status=status.HTTP_200_OK,
            )
