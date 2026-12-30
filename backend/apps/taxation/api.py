# api.py - Exposes tax configuration metadata and blocks live IRN/EWB submission until M0-007 approval.
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, serializers
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.taxation.models import (
    DocumentSequence,
    DocumentTaxComponent,
    ExternalTaxDocument,
    TaxCode,
    TaxRate,
    TaxRegistration,
    TaxReportingExport,
)
from common.api.errors import ConflictError, ErrorEnvelopeSerializer
from common.api.tenant_views import (
    TenantListCreateView,
    TenantReadOnlyListView,
    tenant_request_scope,
)


class TaxRegistrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaxRegistration
        fields = ("id", "branch", "gstin", "legal_name", "state_code", "tax_status", "registration_type", "eligibility", "effective_from", "effective_to")
        read_only_fields = ("id",)


class TaxCodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaxCode
        fields = ("id", "code", "hsn_sac", "description", "item_kind", "is_active")
        read_only_fields = ("id",)


class TaxRateSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaxRate
        fields = ("id", "tax_code", "component", "rate", "effective_from", "effective_to", "treatment", "approval_reference")
        read_only_fields = ("id",)


class DocumentSequenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentSequence
        fields = ("id", "tax_profile", "branch", "fiscal_year", "document_kind", "prefix", "next_number", "is_active")
        read_only_fields = ("id", "next_number")


class ExternalTaxDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExternalTaxDocument
        fields = ("id", "tax_registration", "document_kind", "source_type", "source_id", "provider", "external_number", "ack_number", "status", "registered_at", "expires_at", "cancelled_at")
        read_only_fields = fields


class DocumentTaxComponentSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentTaxComponent
        fields = ("id", "invoice_item", "supplier_bill_item", "credit_note_item", "debit_note_item", "tax_rate", "component", "taxable_base", "rate", "tax_amount", "tax_treatment")
        read_only_fields = fields


class TaxReportingExportSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaxReportingExport
        fields = ("id", "tax_registration", "from_date", "to_date", "report_kind", "status", "generated_at")
        read_only_fields = fields


class TaxRegistrationListCreateView(TenantListCreateView):
    model = TaxRegistration
    serializer_class = TaxRegistrationSerializer
    read_permission = "taxation.read"
    write_permission = "taxation.manage"


class TaxCodeListCreateView(TenantListCreateView):
    model = TaxCode
    serializer_class = TaxCodeSerializer
    read_permission = "taxation.read"
    write_permission = "taxation.manage"
    ordering = ("code", "id")


class TaxRateListCreateView(TenantListCreateView):
    model = TaxRate
    serializer_class = TaxRateSerializer
    read_permission = "taxation.read"
    write_permission = "taxation.manage"


class DocumentSequenceListCreateView(TenantListCreateView):
    model = DocumentSequence
    serializer_class = DocumentSequenceSerializer
    read_permission = "taxation.read"
    write_permission = "taxation.manage"


class ExternalTaxDocumentListView(TenantReadOnlyListView):
    model = ExternalTaxDocument
    serializer_class = ExternalTaxDocumentSerializer
    read_permission = "taxation.read"


class DocumentTaxComponentListView(TenantReadOnlyListView):
    model = DocumentTaxComponent
    serializer_class = DocumentTaxComponentSerializer
    read_permission = "taxation.read"


class TaxReportingExportListView(TenantReadOnlyListView):
    model = TaxReportingExport
    serializer_class = TaxReportingExportSerializer
    read_permission = "taxation.export"


@method_decorator(csrf_protect, name="dispatch")
class SubmitExternalTaxDocumentView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @extend_schema(request=None, responses={409: ErrorEnvelopeSerializer})
    def post(self, request: Request) -> Response:
        with tenant_request_scope(request, permission_code="taxation.submit"):
            raise ConflictError(
                "External GST/IRN/EWB submission is disabled until M0-007 legal and sandbox approval.",
                error_code="tax_provider_approval_required",
            )
