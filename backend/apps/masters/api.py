# api.py - Exposes tenant-scoped masters CRUD and CSV staging preview endpoints.
from typing import Any

from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import permissions, serializers, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.masters.models import (
    Customer,
    ImportBatch,
    PriceList,
    PriceListItem,
    Product,
    ProductCategory,
    ProductVariant,
    Supplier,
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


class CsvPreviewSerializer(serializers.Serializer):
    entity_kind = serializers.CharField(max_length=24)
    file_name = serializers.CharField(max_length=200)
    required_columns = serializers.ListField(child=serializers.CharField(max_length=60), allow_empty=False)
    csv_content = serializers.CharField()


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
            batch = ImportBatch.objects.create(
                organization_id=ctx.organization_id,
                entity_kind=data["entity_kind"],
                file_name=data["file_name"],
                row_count=len(valid_rows) + len(errors),
                error_count=len(errors),
                preview_errors=errors,
                created_by_id=ctx.membership_id,
            )
            return Response(
                {
                    "batch": ImportBatchSerializer(batch).data,
                    "valid_row_count": len(valid_rows),
                    "errors": errors,
                },
                status=status.HTTP_201_CREATED,
            )
