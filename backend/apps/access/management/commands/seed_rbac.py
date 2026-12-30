# seed_rbac.py - Seeds API permissions and grants OWNER roles for specified organizations.
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from apps.access.models import Permission, Role, RolePermission, RoleScopeType, UserRole
from apps.identity.models import normalize_identity_email
from apps.tenancy.models import Membership, MembershipStatus, Organization
from common.db.tenant_context import set_tenant_context
from config.api_v1 import urlpatterns

ACTION_PERMISSION_CODES = (
    "access.grant.manage",
    "configuration.activate",
    "finance.invoice.post",
    "finance.payment.allocate",
    "finance.report.read",
    "masters.import",
    "operations.security.read",
    "procurement.order.approve",
    "sales.order.confirm",
    "taxation.submit",
    "workflow.approval.decide",
)


def collect_api_permission_codes() -> list[str]:
    codes: set[str] = set(ACTION_PERMISSION_CODES)
    for pattern in urlpatterns:
        view_cls = getattr(pattern.callback, "view_class", None)
        if view_cls is None:
            continue
        for attr in ("read_permission", "write_permission", "required_permission"):
            value = getattr(view_cls, attr, None)
            if isinstance(value, str) and value:
                codes.add(value)
    return sorted(codes)


class Command(BaseCommand):
    help = "Seed canonical Permission codes and optionally assign an OWNER role."

    def add_arguments(self, parser: object) -> None:
        parser.add_argument("--organization-slug", default="")
        parser.add_argument("--email", default="")

    def handle(self, *args: object, **options: object) -> None:
        codes = collect_api_permission_codes()
        perms: list[Permission] = []
        for code in codes:
            module_code = code.split(".", 1)[0]
            perm, _ = Permission.objects.get_or_create(
                code=code,
                defaults={"module_code": module_code, "description": code},
            )
            perms.append(perm)
        self.stdout.write(f"Seeded {len(perms)} permissions")

        slug = str(options["organization_slug"]).strip().lower()
        if not slug:
            return
        org = Organization.objects.filter(slug=slug).first()
        if org is None:
            raise CommandError(f"Organization not found: {slug}")

        target_email = normalize_identity_email(str(options["email"]) or None)
        with transaction.atomic():
            set_tenant_context(connection, org.id)
            role, _ = Role.objects.get_or_create(
                organization_id=org.id,
                code="OWNER",
                defaults={"name": "Owner", "is_system": True, "is_active": True},
            )
            for perm in perms:
                RolePermission.objects.get_or_create(
                    organization_id=org.id,
                    role_id=role.id,
                    permission_id=perm.id,
                )
            qs = Membership.objects.filter(organization_id=org.id, status=MembershipStatus.ACTIVE)
            if target_email:
                target_membership = qs.filter(user__email_normalized=target_email).first()
            elif org.owner_user_id:
                target_membership = qs.filter(user_id=org.owner_user_id).first()
            else:
                target_membership = None
            if target_membership is None:
                raise CommandError("No matching active membership found for OWNER role grant.")
            UserRole.objects.get_or_create(
                organization_id=org.id,
                membership_id=target_membership.id,
                role_id=role.id,
                scope_type=RoleScopeType.ORG,
                revoked_at=None,
                defaults={"granted_by_id": target_membership.id},
            )
        self.stdout.write(f"Granted OWNER role in {org.slug} to membership {target_membership.id}")
