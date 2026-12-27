# selectors.py - Provides tenant-scoped location selectors and bootstrap user-membership lookup.
from dataclasses import dataclass
from uuid import UUID

from django.db import connection
from django.db.models import QuerySet

from apps.tenancy.models import Branch, Warehouse


@dataclass(frozen=True)
class UserMembershipSummary:
    organization_id: UUID
    organization_slug: str
    membership_id: UUID
    status: str


def active_branches_for_org(organization_id: UUID) -> QuerySet[Branch]:
    return Branch.objects.filter(organization_id=organization_id, is_active=True).order_by("code")


def active_warehouses_for_org(organization_id: UUID) -> QuerySet[Warehouse]:
    return (
        Warehouse.objects.filter(organization_id=organization_id, is_active=True)
        .select_related("branch")
        .order_by("code")
    )


def active_memberships_for_user(user_id: UUID) -> list[UserMembershipSummary]:
    if not isinstance(user_id, UUID):
        raise TypeError("user_id must be a UUID")
    with connection.cursor() as cur:
        cur.execute(
            """
            SELECT organization_id, organization_slug, membership_id, status
            FROM resolve_user_memberships(%s)
            WHERE status = 'ACTIVE'
            ORDER BY organization_slug
            """,
            (user_id,),
        )
        return [
            UserMembershipSummary(
                organization_id=row[0],
                organization_slug=row[1],
                membership_id=row[2],
                status=row[3],
            )
            for row in cur.fetchall()
        ]
