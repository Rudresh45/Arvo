# models.py - Defines V1 tenant-scoped party, catalog, UOM, pricing, and import staging models.
from decimal import Decimal
from typing import ClassVar

from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower, Trim

from common.db.base_models import TenantScopedModel


class ItemKind(models.TextChoices):
    STOCK = "STOCK", "Stock"
    SERVICE = "SERVICE", "Service"


class AddressType(models.TextChoices):
    BILLING = "BILLING", "Billing"
    SHIPPING = "SHIPPING", "Shipping"


class ImportEntityKind(models.TextChoices):
    CUSTOMER = "CUSTOMER", "Customer"
    SUPPLIER = "SUPPLIER", "Supplier"
    PRODUCT = "PRODUCT", "Product"


class ImportBatchStatus(models.TextChoices):
    STAGED = "STAGED", "Staged"
    VALIDATED = "VALIDATED", "Validated"
    FAILED = "FAILED", "Failed"


class UnitOfMeasure(TenantScopedModel):
    code = models.CharField(max_length=24)
    label = models.CharField(max_length=80)
    dimension = models.CharField(max_length=32, default="COUNT")
    decimal_places = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "units_of_measure"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="uom_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "code"], name="uom_org_code_uniq"),
            models.CheckConstraint(
                condition=Q(decimal_places__lte=6),
                name="uom_decimal_places_max_6",
            ),
        ]


class PriceList(TenantScopedModel):
    code = models.CharField(max_length=40)
    name = models.CharField(max_length=100)
    currency = models.CharField(max_length=3, default="INR")
    valid_from = models.DateField()
    valid_to = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "price_lists"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="price_lists_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "code"], name="price_lists_org_code_uniq"),
            models.CheckConstraint(condition=Q(currency="INR"), name="price_lists_v1_inr_only"),
            models.CheckConstraint(
                condition=Q(valid_to__isnull=True) | Q(valid_to__gte=models.F("valid_from")),
                name="price_lists_valid_dates",
            ),
        ]


class ProductCategory(TenantScopedModel):
    code = models.CharField(max_length=40)
    name = models.CharField(max_length=160)
    parent = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="children",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "product_categories"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="categories_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "code"], name="categories_org_code_uniq"),
            models.CheckConstraint(
                condition=Q(parent__isnull=True) | ~Q(parent=models.F("id")),
                name="categories_no_self_parent",
            ),
        ]


class Product(TenantScopedModel):
    code = models.CharField(max_length=40)
    name = models.CharField(max_length=240)
    category = models.ForeignKey(
        ProductCategory,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="products",
    )
    description = models.TextField(default="", blank=True)
    item_kind = models.CharField(max_length=24, choices=ItemKind.choices, default=ItemKind.STOCK)
    is_active = models.BooleanField(default=True)
    custom_data = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "products"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="products_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "code"], name="products_org_code_uniq"),
        ]


class ProductVariant(TenantScopedModel):
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="variants")
    sku = models.CharField(max_length=80)
    name = models.CharField(max_length=160, default="", blank=True)
    barcode = models.CharField(max_length=80, null=True, blank=True)
    base_uom = models.ForeignKey(
        UnitOfMeasure,
        on_delete=models.PROTECT,
        related_name="base_for_variants",
    )
    attributes = models.JSONField(default=dict, blank=True)
    reorder_level = models.DecimalField(max_digits=20, decimal_places=6, default=Decimal("0.000000"))
    tracking_mode = models.CharField(max_length=24, default="NONE")
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "product_variants"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="variants_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "sku"], name="variants_org_sku_uniq"),
            models.UniqueConstraint(
                Lower(Trim("barcode")),
                "organization",
                condition=Q(barcode__isnull=False),
                name="variants_org_barcode_uniq",
            ),
            models.CheckConstraint(
                condition=Q(reorder_level__gte=0),
                name="variants_reorder_non_negative",
            ),
        ]


class UomConversion(TenantScopedModel):
    variant = models.ForeignKey(
        ProductVariant,
        on_delete=models.PROTECT,
        related_name="uom_conversions",
    )
    from_uom = models.ForeignKey(
        UnitOfMeasure,
        on_delete=models.PROTECT,
        related_name="conversions_from",
    )
    to_uom = models.ForeignKey(
        UnitOfMeasure,
        on_delete=models.PROTECT,
        related_name="conversions_to",
    )
    factor = models.DecimalField(max_digits=20, decimal_places=6)
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "uom_conversions"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="uom_conv_org_id_uniq"),
            models.CheckConstraint(condition=Q(factor__gt=0), name="uom_conv_factor_positive"),
            models.CheckConstraint(
                condition=Q(effective_to__isnull=True) | Q(effective_to__gte=models.F("effective_from")),
                name="uom_conv_valid_dates",
            ),
        ]


class PriceListItem(TenantScopedModel):
    price_list = models.ForeignKey(PriceList, on_delete=models.PROTECT, related_name="items")
    variant = models.ForeignKey(ProductVariant, on_delete=models.PROTECT, related_name="price_items")
    uom = models.ForeignKey(UnitOfMeasure, on_delete=models.PROTECT, related_name="price_items")
    min_quantity = models.DecimalField(max_digits=20, decimal_places=6, default=Decimal("0.000000"))
    unit_price = models.DecimalField(max_digits=20, decimal_places=2)
    valid_from = models.DateField()
    valid_to = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "price_list_items"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["organization", "price_list", "variant", "uom", "min_quantity", "valid_from"],
                name="price_list_items_uniq",
            ),
            models.CheckConstraint(condition=Q(min_quantity__gte=0), name="price_item_min_qty_non_neg"),
            models.CheckConstraint(condition=Q(unit_price__gte=0), name="price_item_unit_price_non_neg"),
            models.CheckConstraint(
                condition=Q(valid_to__isnull=True) | Q(valid_to__gte=models.F("valid_from")),
                name="price_item_valid_dates",
            ),
        ]


class Customer(TenantScopedModel):
    code = models.CharField(max_length=40)
    name = models.CharField(max_length=240)
    legal_name = models.CharField(max_length=240, default="", blank=True)
    gstin = models.CharField(max_length=15, null=True, blank=True)
    tax_treatment = models.CharField(max_length=32, default="UNSPECIFIED")
    payment_terms_days = models.PositiveIntegerField(default=0)
    credit_limit = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    price_list = models.ForeignKey(
        PriceList,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="customers",
    )
    email = models.EmailField(max_length=254, default="", blank=True)
    phone = models.CharField(max_length=32, default="", blank=True)
    is_active = models.BooleanField(default=True)
    custom_data = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "customers"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="customers_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "code"], name="customers_org_code_uniq"),
            models.CheckConstraint(
                condition=Q(credit_limit__isnull=True) | Q(credit_limit__gte=0),
                name="customers_credit_limit_non_neg",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["organization", "name"], name="customers_org_name_idx"),
        ]


class CustomerContact(TenantScopedModel):
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="contacts")
    name = models.CharField(max_length=120)
    designation = models.CharField(max_length=80, default="", blank=True)
    email = models.EmailField(max_length=254, default="", blank=True)
    phone = models.CharField(max_length=32, default="", blank=True)
    is_primary = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "customer_contacts"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["organization", "customer"],
                condition=Q(is_primary=True),
                name="customer_contacts_one_primary",
            ),
        ]


class CustomerAddress(TenantScopedModel):
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="addresses")
    address_type = models.CharField(max_length=24, choices=AddressType.choices)
    line1 = models.CharField(max_length=240)
    line2 = models.CharField(max_length=240, default="", blank=True)
    city = models.CharField(max_length=100)
    state_code = models.CharField(max_length=10)
    postal_code = models.CharField(max_length=20)
    country = models.CharField(max_length=2, default="IN")
    gstin = models.CharField(max_length=15, null=True, blank=True)
    is_default = models.BooleanField(default=False)

    class Meta:
        db_table = "customer_addresses"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["organization", "customer", "address_type"],
                condition=Q(is_default=True),
                name="customer_addresses_one_default",
            ),
        ]


class Supplier(TenantScopedModel):
    code = models.CharField(max_length=40)
    name = models.CharField(max_length=240)
    legal_name = models.CharField(max_length=240, default="", blank=True)
    gstin = models.CharField(max_length=15, null=True, blank=True)
    tax_treatment = models.CharField(max_length=32, default="UNSPECIFIED")
    payment_terms_days = models.PositiveIntegerField(default=0)
    email = models.EmailField(max_length=254, default="", blank=True)
    phone = models.CharField(max_length=32, default="", blank=True)
    is_active = models.BooleanField(default=True)
    custom_data = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "suppliers"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="suppliers_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "code"], name="suppliers_org_code_uniq"),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["organization", "name"], name="suppliers_org_name_idx"),
        ]


class SupplierContact(TenantScopedModel):
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="contacts")
    name = models.CharField(max_length=120)
    designation = models.CharField(max_length=80, default="", blank=True)
    email = models.EmailField(max_length=254, default="", blank=True)
    phone = models.CharField(max_length=32, default="", blank=True)
    is_primary = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "supplier_contacts"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["organization", "supplier"],
                condition=Q(is_primary=True),
                name="supplier_contacts_one_primary",
            ),
        ]


class SupplierAddress(TenantScopedModel):
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="addresses")
    address_type = models.CharField(max_length=24, choices=AddressType.choices)
    line1 = models.CharField(max_length=240)
    line2 = models.CharField(max_length=240, default="", blank=True)
    city = models.CharField(max_length=100)
    state_code = models.CharField(max_length=10)
    postal_code = models.CharField(max_length=20)
    country = models.CharField(max_length=2, default="IN")
    gstin = models.CharField(max_length=15, null=True, blank=True)
    is_default = models.BooleanField(default=False)

    class Meta:
        db_table = "supplier_addresses"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["organization", "supplier", "address_type"],
                condition=Q(is_default=True),
                name="supplier_addresses_one_default",
            ),
        ]


class SupplierProduct(TenantScopedModel):
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="supplier_products")
    variant = models.ForeignKey(ProductVariant, on_delete=models.PROTECT, related_name="supplier_links")
    supplier_sku = models.CharField(max_length=80, default="", blank=True)
    purchase_uom = models.ForeignKey(
        UnitOfMeasure,
        on_delete=models.PROTECT,
        related_name="supplier_product_links",
    )
    min_order_qty = models.DecimalField(max_digits=20, decimal_places=6, null=True, blank=True)
    lead_days = models.PositiveIntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "supplier_products"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["organization", "supplier", "variant", "purchase_uom"],
                name="supplier_products_uniq",
            ),
            models.CheckConstraint(
                condition=Q(min_order_qty__isnull=True) | Q(min_order_qty__gt=0),
                name="supplier_products_min_qty_pos",
            ),
        ]


class ImportBatch(TenantScopedModel):
    entity_kind = models.CharField(max_length=24, choices=ImportEntityKind.choices)
    status = models.CharField(
        max_length=24,
        choices=ImportBatchStatus.choices,
        default=ImportBatchStatus.STAGED,
    )
    file_name = models.CharField(max_length=200)
    row_count = models.PositiveIntegerField(default=0)
    error_count = models.PositiveIntegerField(default=0)
    preview_errors = models.JSONField(default=list, blank=True)
    created_by = models.ForeignKey(
        "tenancy.Membership",
        on_delete=models.PROTECT,
        related_name="import_batches",
    )

    class Meta:
        db_table = "import_batches"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="import_batches_org_id_uniq"),
        ]
