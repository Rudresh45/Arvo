# api.py - Exposes tenant-scoped masters CRUD and CSV staging preview endpoints.
from typing import Any

from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import permissions, serializers, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.services import record_audit_event
from apps.integrations.models import ImportRow
from apps.masters.models import (
    Customer,
    CustomerAddress,
    CustomerContact,
    ImportBatch,
    PriceList,
    PriceListItem,
    Product,
    ProductCategory,
    ProductVariant,
    Supplier,
    SupplierAddress,
    SupplierContact,
    SupplierProduct,
    UnitOfMeasure,
    UomConversion,
)
from apps.masters.services import preview_csv_import
from common.api.errors import ValidationAppError
from common.api.tenant_views import (
    TenantDetailView,
    TenantListCreateView,
    TenantReadOnlyListView,
    tenant_request_scope,
)


class UnitOfMeasureSerializer(serializers.ModelSerializer):
    class Meta:
        model = UnitOfMeasure
        fields = ("id", "code", "label", "dimension", "decimal_places", "is_active")
        read_only_fields = ("id",)


class UomConversionSerializer(serializers.ModelSerializer):
    class Meta:
        model = UomConversion
        fields = ("id", "variant", "from_uom", "to_uom", "factor", "effective_from", "effective_to")
        read_only_fields = ("id",)


class ProductCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductCategory
        fields = ("id", "code", "name", "parent", "is_active")
        read_only_fields = ("id",)


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = (
            "id",
            "code",
            "name",
            "category",
            "description",
            "item_kind",
            "is_active",
            "custom_data",
            "version",
        )
        read_only_fields = ("id", "version")


class ProductVariantSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductVariant
        fields = ("id", "product", "sku", "name", "barcode", "base_uom", "attributes", "reorder_level", "tracking_mode", "is_active", "version")
        read_only_fields = ("id", "version")


class PriceListSerializer(serializers.ModelSerializer):
    class Meta:
        model = PriceList
        fields = ("id", "code", "name", "currency", "valid_from", "valid_to", "is_active")
        read_only_fields = ("id",)


class PriceListItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = PriceListItem
        fields = ("id", "price_list", "variant", "uom", "min_quantity", "unit_price", "valid_from", "valid_to")
        read_only_fields = ("id",)


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = (
            "id",
            "code",
            "name",
            "legal_name",
            "gstin",
            "tax_treatment",
            "payment_terms_days",
            "credit_limit",
            "price_list",
            "email",
            "phone",
            "is_active",
            "custom_data",
            "version",
        )
        read_only_fields = ("id", "version")


class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = (
            "id",
            "code",
            "name",
            "legal_name",
            "gstin",
            "tax_treatment",
            "payment_terms_days",
            "email",
            "phone",
            "is_active",
            "custom_data",
            "version",
        )
        read_only_fields = ("id", "version")


class ImportBatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = ImportBatch
        fields = ("id", "entity_kind", "status", "file_name", "row_count", "error_count", "preview_errors", "created_at")
        read_only_fields = fields


MAX_CSV_BYTES = 2 * 1024 * 1024
MAX_CSV_ROWS = 5000


class CsvPreviewSerializer(serializers.Serializer):
    entity_kind = serializers.CharField(max_length=24)
    file_name = serializers.CharField(max_length=200)
    required_columns = serializers.ListField(child=serializers.CharField(max_length=60), allow_empty=False)
    csv_content = serializers.CharField(max_length=MAX_CSV_BYTES)


class UomListCreateView(TenantListCreateView):
    model = UnitOfMeasure
    serializer_class = UnitOfMeasureSerializer
    read_permission = "masters.read"
    write_permission = "masters.manage"
    ordering = ("code", "id")


class UomConversionListCreateView(TenantListCreateView):
    model = UomConversion
    serializer_class = UomConversionSerializer
    read_permission = "masters.read"
    write_permission = "masters.manage"


class ProductCategoryListCreateView(TenantListCreateView):
    model = ProductCategory
    serializer_class = ProductCategorySerializer
    read_permission = "masters.read"
    write_permission = "masters.manage"
    ordering = ("code", "id")


class ProductListCreateView(TenantListCreateView):
    model = Product
    serializer_class = ProductSerializer
    read_permission = "masters.read"
    write_permission = "masters.manage"
    ordering = ("name", "id")


class ProductDetailView(TenantDetailView):
    model = Product
    serializer_class = ProductSerializer
    read_permission = "masters.read"
    write_permission = "masters.manage"


class ProductVariantListCreateView(TenantListCreateView):
    model = ProductVariant
    serializer_class = ProductVariantSerializer
    read_permission = "masters.read"
    write_permission = "masters.manage"
    ordering = ("sku", "id")


class PriceListListCreateView(TenantListCreateView):
    model = PriceList
    serializer_class = PriceListSerializer
    read_permission = "masters.read"
    write_permission = "masters.manage"
    ordering = ("code", "id")


class PriceListItemListCreateView(TenantListCreateView):
    model = PriceListItem
    serializer_class = PriceListItemSerializer
    read_permission = "masters.read"
    write_permission = "masters.manage"


class CustomerListCreateView(TenantListCreateView):
    model = Customer
    serializer_class = CustomerSerializer
    read_permission = "masters.read"
    write_permission = "masters.manage"
    ordering = ("code", "id")


class CustomerDetailView(TenantDetailView):
    model = Customer
    serializer_class = CustomerSerializer
    read_permission = "masters.read"
    write_permission = "masters.manage"


class SupplierListCreateView(TenantListCreateView):
    model = Supplier
    serializer_class = SupplierSerializer
    read_permission = "masters.read"
    write_permission = "masters.manage"
    ordering = ("code", "id")


class SupplierDetailView(TenantDetailView):
    model = Supplier
    serializer_class = SupplierSerializer
    read_permission = "masters.read"
    write_permission = "masters.manage"


class ImportBatchListView(TenantReadOnlyListView):
    model = ImportBatch
    serializer_class = ImportBatchSerializer
    read_permission = "masters.import"


@method_decorator(csrf_protect, name="dispatch")
class ImportCsvPreviewView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @extend_schema(
        request=CsvPreviewSerializer,
        responses={
            201: inline_serializer(
                name="CsvPreviewResponse",
                fields={
                    "batch": ImportBatchSerializer(),
                    "valid_row_count": serializers.IntegerField(),
                    "errors": serializers.ListField(child=serializers.DictField()),
                },
            )
        },
    )
    def post(self, request: Request) -> Response:
        with tenant_request_scope(request, permission_code="masters.import") as ctx:
            serializer = CsvPreviewSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            data: dict[str, Any] = serializer.validated_data
            try:
                valid_rows, errors = preview_csv_import(
                    data["csv_content"],
                    required_columns=tuple(data["required_columns"]),
                )
            except ValueError as exc:
                raise ValidationAppError(str(exc)) from exc
            if len(valid_rows) + len(errors) > MAX_CSV_ROWS:
                raise ValidationAppError(f"CSV exceeds maximum allowed row count ({MAX_CSV_ROWS}).")
            batch = ImportBatch.objects.create(
                organization_id=ctx.organization_id,
                entity_kind=data["entity_kind"],
                file_name=data["file_name"],
                row_count=len(valid_rows) + len(errors),
                error_count=len(errors),
                preview_errors=errors,
                created_by_id=ctx.membership_id,
            )
            staged_rows = [
                ImportRow(
                    organization_id=ctx.organization_id,
                    batch_id=batch.id,
                    row_no=idx,
                    normalized_data=row,
                    validation_errors=[],
                    status="VALID",
                )
                for idx, row in enumerate(valid_rows, start=1)
            ]
            if staged_rows:
                ImportRow.objects.bulk_create(staged_rows, batch_size=500)
            record_audit_event(
                organization_id=ctx.organization_id,
                actor_user_id=ctx.user_id,
                actor_membership_id=ctx.membership_id,
                action="import_batches.previewed",
                target_type="import_batches",
                target_id=str(batch.pk),
                metadata={"row_count": batch.row_count, "error_count": batch.error_count},
                request_id=ctx.request_id,
            )
            return Response(
                {
                    "batch": ImportBatchSerializer(batch).data,
                    "valid_row_count": len(valid_rows),
                    "errors": errors,
                },
                status=status.HTTP_201_CREATED,
            )


class CustomerContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerContact
        fields = ("id", "customer", "name", "designation", "email", "phone", "is_primary", "is_active")
        read_only_fields = ("id",)


class CustomerAddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerAddress
        fields = ("id", "customer", "address_type", "line1", "line2", "city", "state_code", "postal_code", "country", "gstin", "is_default")
        read_only_fields = ("id",)


class SupplierContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupplierContact
        fields = ("id", "supplier", "name", "designation", "email", "phone", "is_primary", "is_active")
        read_only_fields = ("id",)


class SupplierAddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupplierAddress
        fields = ("id", "supplier", "address_type", "line1", "line2", "city", "state_code", "postal_code", "country", "gstin", "is_default")
        read_only_fields = ("id",)


class SupplierProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupplierProduct
        fields = ("id", "supplier", "variant", "supplier_sku", "purchase_uom", "min_order_qty", "lead_days", "is_active")
        read_only_fields = ("id",)


class CustomerContactListCreateView(TenantListCreateView):
    model = CustomerContact
    serializer_class = CustomerContactSerializer
    read_permission = "masters.read"
    write_permission = "masters.manage"


class CustomerAddressListCreateView(TenantListCreateView):
    model = CustomerAddress
    serializer_class = CustomerAddressSerializer
    read_permission = "masters.read"
    write_permission = "masters.manage"


class SupplierContactListCreateView(TenantListCreateView):
    model = SupplierContact
    serializer_class = SupplierContactSerializer
    read_permission = "masters.read"
    write_permission = "masters.manage"


class SupplierAddressListCreateView(TenantListCreateView):
    model = SupplierAddress
    serializer_class = SupplierAddressSerializer
    read_permission = "masters.read"
    write_permission = "masters.manage"


class SupplierProductListCreateView(TenantListCreateView):
    model = SupplierProduct
    serializer_class = SupplierProductSerializer
    read_permission = "masters.read"
    write_permission = "masters.manage"
