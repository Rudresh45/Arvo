# api.py - Exposes tenant-scoped accounts, fiscal periods, journals, billing, and settlement APIs.
from decimal import Decimal
from typing import Any
from uuid import UUID

from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import permissions, serializers, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.finance.models import (
    Account,
    AccountMapping,
    AllocationAction,
    BillMatch,
    CreditNote,
    DocumentCharge,
    FiscalPeriod,
    FiscalYear,
    Invoice,
    JournalEntry,
    OpenItem,
    OpenItemAdjustment,
    OpenItemStatus,
    Payment,
    PaymentAllocation,
    PurchaseDebitNote,
    SupplierBill,
)
from apps.finance.services import validate_allocation_amount
from common.api.errors import ConflictError, NotFoundError, ValidationAppError
from common.api.tenant_views import (
    TenantContext,
    TenantDetailView,
    TenantListCreateView,
    TenantReadOnlyListView,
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
        read_only_fields = ("id",)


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
        read_only_fields = ("id",)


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


class InvoiceListCreateView(TenantListCreateView):
    model = Invoice
    serializer_class = InvoiceSerializer
    read_permission = "finance.invoice.read"
    write_permission = "finance.invoice.manage"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class InvoiceDetailView(TenantDetailView):
    model = Invoice
    serializer_class = InvoiceSerializer
    read_permission = "finance.invoice.read"
    write_permission = "finance.invoice.manage"


class SupplierBillListCreateView(TenantListCreateView):
    model = SupplierBill
    serializer_class = SupplierBillSerializer
    read_permission = "finance.bill.read"
    write_permission = "finance.bill.manage"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class SupplierBillDetailView(TenantDetailView):
    model = SupplierBill
    serializer_class = SupplierBillSerializer
    read_permission = "finance.bill.read"
    write_permission = "finance.bill.manage"


class BillMatchListCreateView(TenantListCreateView):
    model = BillMatch
    serializer_class = BillMatchSerializer
    read_permission = "finance.bill.read"
    write_permission = "finance.bill.match"


class CreditNoteListCreateView(TenantListCreateView):
    model = CreditNote
    serializer_class = CreditNoteSerializer
    read_permission = "finance.credit_note.read"
    write_permission = "finance.credit_note.manage"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class PurchaseDebitNoteListCreateView(TenantListCreateView):
    model = PurchaseDebitNote
    serializer_class = PurchaseDebitNoteSerializer
    read_permission = "finance.debit_note.read"
    write_permission = "finance.debit_note.manage"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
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


@method_decorator(csrf_protect, name="dispatch")
class AllocatePaymentView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request: Request) -> Response:
        with tenant_request_scope(request, permission_code="finance.payment.allocate") as ctx:
            serializer = AllocatePaymentSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            data = serializer.validated_data
            payment = (
                Payment.objects.select_for_update()
                .filter(organization_id=ctx.organization_id, pk=data["payment_id"])
                .first()
            )
            open_item = (
                OpenItem.objects.select_for_update()
                .filter(organization_id=ctx.organization_id, pk=data["open_item_id"])
                .first()
            )
            if payment is None or open_item is None:
                raise NotFoundError("Payment or open item not found.")
            if payment.currency != open_item.currency:
                raise ValidationAppError("Payment and open item currency must match.")
            if payment.customer_id != open_item.customer_id or payment.supplier_id != open_item.supplier_id:
                raise ValidationAppError("Payment and open item counterparty must match.")
            applied = Decimal("0.00")
            for alloc in PaymentAllocation.objects.filter(
                organization_id=ctx.organization_id, payment_id=payment.id
            ):
                applied += alloc.amount if alloc.action == AllocationAction.APPLY else -alloc.amount
            unapplied = payment.amount - applied
            try:
                remaining = validate_allocation_amount(
                    amount=data["amount"],
                    unapplied_payment=unapplied,
                    outstanding_item=open_item.outstanding_amount,
                )
            except (TypeError, ValueError) as exc:
                raise ValidationAppError(str(exc)) from exc
            allocation = PaymentAllocation.objects.create(
                organization_id=ctx.organization_id,
                payment_id=payment.id,
                open_item_id=open_item.id,
                amount=data["amount"],
                allocation_date=data["allocation_date"],
                action=AllocationAction.APPLY,
            )
            open_item.outstanding_amount = remaining
            open_item.status = OpenItemStatus.SETTLED if remaining == 0 else OpenItemStatus.PARTIAL
            open_item.save(update_fields=["outstanding_amount", "status", "updated_at"])
            return Response(PaymentAllocationSerializer(allocation).data, status=status.HTTP_201_CREATED)


@method_decorator(csrf_protect, name="dispatch")
class PolicyGatedInvoicePostView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request: Request, pk: UUID) -> Response:
        with tenant_request_scope(request, permission_code="finance.invoice.post") as ctx:
            if not Invoice.objects.filter(organization_id=ctx.organization_id, pk=pk).exists():
                raise NotFoundError()
            raise ConflictError(
                "Invoice posting requires approved M0-003 CA accounting policy and account mappings.",
                error_code="policy_approval_required",
            )
