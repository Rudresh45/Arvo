# api.py - Exposes tenant-scoped accounts, fiscal periods, journals, billing, and settlement APIs.
import json
from datetime import date
from decimal import Decimal
from typing import Any
from uuid import UUID

from django.db.models import Sum
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import permissions, serializers, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.services import record_audit_event
from apps.finance.models import (
    Account,
    AccountMapping,
    AccountType,
    AllocationAction,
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
    OpenItemStatus,
    Payment,
    PaymentAllocation,
    PaymentDirection,
    PurchaseDebitNote,
    PurchaseDebitNoteItem,
    SupplierBill,
    SupplierBillItem,
)
from apps.finance.services import validate_allocation_amount
from apps.posting.models import IdempotencyKey, IdempotencyState
from apps.posting.services import hash_command_payload, verify_idempotency_hash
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
    scope_branch_field = "branch"


class InvoiceListCreateView(TenantListCreateView):
    model = Invoice
    serializer_class = InvoiceSerializer
    read_permission = "finance.invoice.read"
    write_permission = "finance.invoice.manage"
    scope_branch_field = "branch"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class InvoiceDetailView(TenantDetailView):
    model = Invoice
    serializer_class = InvoiceSerializer
    read_permission = "finance.invoice.read"
    write_permission = "finance.invoice.manage"
    scope_branch_field = "branch"


class SupplierBillListCreateView(TenantListCreateView):
    model = SupplierBill
    serializer_class = SupplierBillSerializer
    read_permission = "finance.bill.read"
    write_permission = "finance.bill.manage"
    scope_branch_field = "branch"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class SupplierBillDetailView(TenantDetailView):
    model = SupplierBill
    serializer_class = SupplierBillSerializer
    read_permission = "finance.bill.read"
    write_permission = "finance.bill.manage"
    scope_branch_field = "branch"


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
    scope_branch_field = "branch"

    def perform_create(self, serializer: serializers.Serializer, ctx: TenantContext) -> Any:
        return serializer.save(organization_id=ctx.organization_id, created_by_id=ctx.membership_id)


class PurchaseDebitNoteListCreateView(TenantListCreateView):
    model = PurchaseDebitNote
    serializer_class = PurchaseDebitNoteSerializer
    read_permission = "finance.debit_note.read"
    write_permission = "finance.debit_note.manage"
    scope_branch_field = "branch"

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


@method_decorator(csrf_protect, name="dispatch")
class AllocatePaymentView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request: Request) -> Response:
        idem_key_raw = request.headers.get("Idempotency-Key", "").strip()
        if not idem_key_raw:
            raise ValidationAppError("Idempotency-Key header is required.")
        if len(idem_key_raw) > 150:
            raise ValidationAppError("Idempotency-Key must be at most 150 characters.")
        with tenant_request_scope(request, permission_code="finance.payment.allocate") as ctx:
            serializer = AllocatePaymentSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            data = serializer.validated_data
            req_hash = hash_command_payload(
                {
                    "payment_id": data["payment_id"],
                    "open_item_id": data["open_item_id"],
                    "amount": data["amount"],
                    "allocation_date": data["allocation_date"].isoformat(),
                }
            )
            idem = (
                IdempotencyKey.objects.select_for_update()
                .filter(
                    organization_id=ctx.organization_id,
                    operation="finance.payment.allocate",
                    actor_membership_id=ctx.membership_id,
                    key=idem_key_raw,
                )
                .first()
            )
            if idem is not None:
                verify_idempotency_hash(idem.request_hash, req_hash)
                if idem.state == IdempotencyState.COMPLETED and idem.result is not None:
                    return Response(idem.result, status=idem.response_status or status.HTTP_200_OK)
                raise ConflictError("Idempotent allocation request is already in progress.")
            idem = IdempotencyKey.objects.create(
                organization_id=ctx.organization_id,
                operation="finance.payment.allocate",
                actor_membership_id=ctx.membership_id,
                key=idem_key_raw,
                request_hash=req_hash,
                state=IdempotencyState.STARTED,
            )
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
            if payment.status not in ("APPROVED", "POSTED"):
                raise ConflictError(
                    f"Only APPROVED or POSTED payments can be allocated (got {payment.status}).",
                    error_code="invalid_payment_state",
                )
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
            result_data = json.loads(json.dumps(PaymentAllocationSerializer(allocation).data, default=str))
            idem.state = IdempotencyState.COMPLETED
            idem.response_status = status.HTTP_201_CREATED
            idem.response_reference = allocation.id
            idem.result = result_data
            idem.save(update_fields=["state", "response_status", "response_reference", "result", "updated_at"])
            record_audit_event(
                organization_id=ctx.organization_id,
                actor_user_id=ctx.user_id,
                actor_membership_id=ctx.membership_id,
                action="payment_allocations.applied",
                target_type="payment_allocations",
                target_id=str(allocation.id),
                metadata={"payment_id": str(payment.id), "open_item_id": str(open_item.id), "amount": str(data["amount"])},
                request_id=ctx.request_id,
            )
            return Response(result_data, status=status.HTTP_201_CREATED)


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


class InvoiceItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = InvoiceItem
        fields = ("id", "invoice", "delivery_item", "sales_order_item", "line_no", "variant", "description", "uom", "quantity", "uom_factor", "base_qty", "unit_price", "discount_amount", "taxable_amount", "tax_amount", "line_total")
        read_only_fields = ("id",)


class SupplierBillItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupplierBillItem
        fields = ("id", "supplier_bill", "purchase_order_item", "account", "line_no", "variant", "description", "uom", "quantity", "uom_factor", "base_qty", "unit_price", "discount_amount", "taxable_amount", "tax_amount", "line_total")
        read_only_fields = ("id",)


class CreditNoteItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = CreditNoteItem
        fields = ("id", "credit_note", "invoice_item", "sales_return_item", "line_no", "base_qty", "net_amount", "tax_amount", "gross_amount")
        read_only_fields = ("id",)


class PurchaseDebitNoteItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseDebitNoteItem
        fields = ("id", "debit_note", "supplier_bill_item", "purchase_return_item", "line_no", "base_qty", "net_amount", "tax_amount", "gross_amount")
        read_only_fields = ("id",)


class InvoiceItemListCreateView(TenantListCreateView):
    model = InvoiceItem
    serializer_class = InvoiceItemSerializer
    read_permission = "finance.invoice.read"
    write_permission = "finance.invoice.manage"
    ordering = ("invoice_id", "line_no", "id")


class SupplierBillItemListCreateView(TenantListCreateView):
    model = SupplierBillItem
    serializer_class = SupplierBillItemSerializer
    read_permission = "finance.bill.read"
    write_permission = "finance.bill.manage"
    ordering = ("supplier_bill_id", "line_no", "id")


class CreditNoteItemListCreateView(TenantListCreateView):
    model = CreditNoteItem
    serializer_class = CreditNoteItemSerializer
    read_permission = "finance.credit_note.read"
    write_permission = "finance.credit_note.manage"
    ordering = ("credit_note_id", "line_no", "id")


class PurchaseDebitNoteItemListCreateView(TenantListCreateView):
    model = PurchaseDebitNoteItem
    serializer_class = PurchaseDebitNoteItemSerializer
    read_permission = "finance.debit_note.read"
    write_permission = "finance.debit_note.manage"
    ordering = ("debit_note_id", "line_no", "id")


class AgingReportView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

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
            buckets = {
                "current": Decimal("0.00"),
                "days_1_30": Decimal("0.00"),
                "days_31_60": Decimal("0.00"),
                "days_61_90": Decimal("0.00"),
                "days_90_plus": Decimal("0.00"),
            }
            items = OpenItem.objects.filter(
                organization_id=ctx.organization_id,
                direction=direction,
                outstanding_amount__gt=0,
            ).values_list("due_date", "outstanding_amount")
            for due_date, outstanding in items:
                overdue = (as_of - due_date).days
                if overdue <= 0:
                    buckets["current"] += outstanding
                elif overdue <= 30:
                    buckets["days_1_30"] += outstanding
                elif overdue <= 60:
                    buckets["days_31_60"] += outstanding
                elif overdue <= 90:
                    buckets["days_61_90"] += outstanding
                else:
                    buckets["days_90_plus"] += outstanding
            total = sum(buckets.values(), Decimal("0.00"))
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
