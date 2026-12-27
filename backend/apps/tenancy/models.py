# models.py - Defines global organizations and tenant-scoped branches, warehouses, memberships, and invitations.
from typing import ClassVar

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower, Trim

from common.db.base_models import TenantScopedModel, UUIDTimestampModel


class OrganizationStatus(models.TextChoices):
    TRIAL = "TRIAL", "Trial"
    ACTIVE = "ACTIVE", "Active"
    SUSPENDED = "SUSPENDED", "Suspended"
    CLOSED = "CLOSED", "Closed"


class MembershipStatus(models.TextChoices):
    INVITED = "INVITED", "Invited"
    ACTIVE = "ACTIVE", "Active"
    SUSPENDED = "SUSPENDED", "Suspended"
    REVOKED = "REVOKED", "Revoked"


class InvitationStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    ACCEPTED = "ACCEPTED", "Accepted"
    EXPIRED = "EXPIRED", "Expired"
    REVOKED = "REVOKED", "Revoked"


class WarehouseType(models.TextChoices):
    MAIN = "MAIN", "Main"
    YARD = "YARD", "Yard"
    TRANSIT = "TRANSIT", "Transit"
    DAMAGE = "DAMAGE", "Damage"


class Organization(UUIDTimestampModel):
    slug = models.SlugField(max_length=100, unique=True)
    legal_name = models.CharField(max_length=250)
    trade_name = models.CharField(max_length=250, null=True, blank=True)
    timezone = models.CharField(max_length=64, default="Asia/Kolkata")
    base_currency = models.CharField(max_length=3, default="INR")
    status = models.CharField(
        max_length=32,
        choices=OrganizationStatus.choices,
        default=OrganizationStatus.TRIAL,
    )
    owner_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="owned_organizations",
    )

    class Meta:
        db_table = "organizations"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(base_currency="INR"),
                name="organizations_v1_inr_only",
            ),
            models.CheckConstraint(
                condition=Q(slug=Lower(Trim("slug"))) & ~Q(slug=""),
                name="organizations_slug_canonical",
            ),
        ]

    def __str__(self) -> str:
        return self.slug


class Branch(TenantScopedModel):
    code = models.CharField(max_length=40)
    name = models.CharField(max_length=160)
    address = models.JSONField(default=dict, blank=True)
    state_code = models.CharField(max_length=10, null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "branches"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="branches_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "code"], name="branches_org_code_uniq"),
        ]

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"


class Warehouse(TenantScopedModel):
    branch = models.ForeignKey(
        Branch,
        on_delete=models.PROTECT,
        related_name="warehouses",
    )
    code = models.CharField(max_length=40)
    name = models.CharField(max_length=160)
    warehouse_type = models.CharField(
        max_length=24,
        choices=WarehouseType.choices,
        default=WarehouseType.MAIN,
    )
    address = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "warehouses"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="warehouses_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "code"], name="warehouses_org_code_uniq"),
        ]

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"


class Membership(TenantScopedModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="memberships",
    )
    staff_username = models.CharField(max_length=80, null=True, blank=True)
    status = models.CharField(
        max_length=32,
        choices=MembershipStatus.choices,
        default=MembershipStatus.INVITED,
    )
    joined_at = models.DateTimeField(null=True, blank=True)
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="sent_membership_invites",
    )

    class Meta:
        db_table = "memberships"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="memberships_org_id_uniq"),
            models.UniqueConstraint(fields=["organization", "user"], name="memberships_org_user_uniq"),
            models.UniqueConstraint(
                Lower(Trim("staff_username")),
                "organization",
                condition=Q(staff_username__isnull=False),
                name="memberships_org_staff_username_uniq",
            ),
            models.CheckConstraint(
                condition=Q(staff_username__isnull=True)
                | (Q(staff_username=Lower(Trim("staff_username"))) & ~Q(staff_username="")),
                name="memberships_staff_username_canonical",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["user", "organization"], name="memberships_user_org_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.organization_id}:{self.user_id}:{self.status}"


class Invitation(TenantScopedModel):
    email = models.EmailField(max_length=254, null=True, blank=True)
    staff_username = models.CharField(max_length=80, null=True, blank=True)
    token_digest = models.CharField(max_length=64, unique=True)
    invited_by = models.ForeignKey(
        Membership,
        on_delete=models.PROTECT,
        related_name="issued_invitations",
    )
    expires_at = models.DateTimeField()
    consumed_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=24,
        choices=InvitationStatus.choices,
        default=InvitationStatus.PENDING,
    )

    class Meta:
        db_table = "invitations"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["organization", "id"], name="invitations_org_id_uniq"),
            models.CheckConstraint(
                condition=Q(email__isnull=False) | Q(staff_username__isnull=False),
                name="invitations_requires_target",
            ),
        ]
