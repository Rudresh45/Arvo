# models.py - Defines module registry, templates, versioned configs, custom fields, and org settings.
from typing import ClassVar

from django.db import models
from django.db.models import Q

from common.db.base_models import TenantScopedModel, UUIDTimestampModel


class TemplateStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    PUBLISHED = "PUBLISHED", "Published"


class ConfigVersionStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    VALIDATED = "VALIDATED", "Validated"
    ACTIVE = "ACTIVE", "Active"
    RETIRED = "RETIRED", "Retired"


class CustomFieldType(models.TextChoices):
    TEXT = "TEXT", "Text"
    INTEGER = "INTEGER", "Integer"
    DECIMAL = "DECIMAL", "Decimal"
    BOOLEAN = "BOOLEAN", "Boolean"
    DATE = "DATE", "Date"
    SELECT = "SELECT", "Select"


class ModuleRegistry(UUIDTimestampModel):
    code = models.CharField(max_length=80, unique=True)
    name = models.CharField(max_length=120)
    introduced_version = models.CharField(max_length=40, default="1.0.0")
    capabilities = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "module_registry"

    def __str__(self) -> str:
        return self.code


class BusinessTemplate(UUIDTimestampModel):
    code = models.CharField(max_length=80)
    template_version = models.PositiveIntegerField()
    name = models.CharField(max_length=150)
    industry = models.CharField(max_length=80)
    config_schema_version = models.PositiveIntegerField(default=1)
    template_data = models.JSONField(default=dict)
    status = models.CharField(
        max_length=24,
        choices=TemplateStatus.choices,
        default=TemplateStatus.DRAFT,
    )
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "business_templates"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["code", "template_version"],
                name="business_templates_code_ver_uniq",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.code}@v{self.template_version}"


class ConfigurationVersion(TenantScopedModel):
    number = models.PositiveIntegerField()
    template = models.ForeignKey(
        BusinessTemplate,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="configuration_versions",
    )
    previous = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="next_versions",
    )
    config = models.JSONField(default=dict)
    checksum = models.CharField(max_length=64)
    status = models.CharField(
        max_length=24,
        choices=ConfigVersionStatus.choices,
        default=ConfigVersionStatus.DRAFT,
    )
    activated_at = models.DateTimeField(null=True, blank=True)
    activated_by = models.ForeignKey(
        "tenancy.Membership",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="activated_configurations",
    )

    class Meta:
        db_table = "configuration_versions"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="config_versions_org_id_uniq"),
            models.UniqueConstraint(
                fields=["organization", "number"],
                name="config_versions_org_num_uniq",
            ),
            models.UniqueConstraint(
                fields=["organization"],
                condition=Q(status=ConfigVersionStatus.ACTIVE),
                name="config_versions_one_active_per_org",
            ),
        ]


class OrganizationModule(TenantScopedModel):
    configuration = models.ForeignKey(
        ConfigurationVersion,
        on_delete=models.PROTECT,
        related_name="modules",
    )
    module = models.ForeignKey(
        ModuleRegistry,
        on_delete=models.PROTECT,
        related_name="organization_links",
    )
    enabled = models.BooleanField(default=False)
    settings = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "organization_modules"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["organization", "configuration", "module"],
                name="org_modules_org_cfg_mod_uniq",
            ),
        ]


class CustomFieldDefinition(TenantScopedModel):
    configuration = models.ForeignKey(
        ConfigurationVersion,
        on_delete=models.PROTECT,
        related_name="custom_fields",
    )
    entity_code = models.CharField(max_length=60)
    field_key = models.CharField(max_length=80)
    label = models.CharField(max_length=100)
    field_type = models.CharField(max_length=24, choices=CustomFieldType.choices)
    required = models.BooleanField(default=False)
    validation = models.JSONField(default=dict, blank=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "custom_field_definitions"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["organization", "configuration", "entity_code", "field_key"],
                name="custom_fields_org_cfg_entity_key_uniq",
            ),
        ]


class OrganizationSettings(TenantScopedModel):
    timezone = models.CharField(max_length=64, default="Asia/Kolkata")
    fiscal_year_start_month = models.PositiveSmallIntegerField(default=4)
    default_currency = models.CharField(max_length=3, default="INR")
    locale = models.CharField(max_length=20, default="en-IN")
    active_config = models.ForeignKey(
        ConfigurationVersion,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="active_for_settings",
    )
    default_branch = models.ForeignKey(
        "tenancy.Branch",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="default_for_settings",
    )
    settings = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "organization_settings"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization"], name="org_settings_one_per_org"),
            models.CheckConstraint(
                condition=Q(fiscal_year_start_month__gte=1) & Q(fiscal_year_start_month__lte=12),
                name="org_settings_valid_fy_month",
            ),
            models.CheckConstraint(
                condition=Q(default_currency="INR"),
                name="org_settings_v1_inr_only",
            ),
        ]
