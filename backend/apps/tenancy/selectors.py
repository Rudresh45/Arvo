# selectors.py - Provides tenant-scoped read queries for active organizations and locations.
from uuid import UUID

from django.db.models import QuerySet

from apps.tenancy.models import Branch, Membership, MembershipStatus, Warehouse


def active_branches_for_org(organization_id: UUID) -> QuerySet[Branch]:
    return Branch.objects.filter(organization_id=organization_id, is_active=True).order_by("code")


def active_warehouses_for_org(organization_id: UUID) -> QuerySet[Warehouse]:
    return (
        Warehouse.objects.filter(organization_id=organization_id, is_active=True)
        .select_related("branch")
        .order_by("code")
    )


def active_memberships_for_user(user_id: UUID) -> QuerySet[Membership]:
    return (
        Membership.objects.filter(user_id=user_id, status=MembershipStatus.ACTIVE)
        .select_related("organization")
        .order_by("organization__slug")
    )
