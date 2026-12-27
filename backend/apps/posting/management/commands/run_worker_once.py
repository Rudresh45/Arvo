# run_worker_once.py - Claims and marks due durable jobs for a tenant using skip-locked leases.
from datetime import timedelta
from uuid import UUID

from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.db.models import Q
from django.utils import timezone

from apps.posting.models import DurableJob, DurableJobStatus
from common.db.tenant_context import set_tenant_context


class Command(BaseCommand):
    help = "Claim one batch of due durable jobs for an organization."

    def add_arguments(self, parser: object) -> None:
        parser.add_argument("--organization-id", required=True)
        parser.add_argument("--lease-owner", default="worker-cli")
        parser.add_argument("--lease-seconds", type=int, default=60)
        parser.add_argument("--limit", type=int, default=10)

    def handle(self, *args: object, **options: object) -> None:
        try:
            org_id = UUID(str(options["organization_id"]))
        except ValueError as exc:
            raise CommandError("Invalid --organization-id UUID") from exc
        lease_seconds = int(options["lease_seconds"])  # type: ignore[arg-type]
        limit = int(options["limit"])  # type: ignore[arg-type]
        if lease_seconds < 1 or limit < 1:
            raise CommandError("lease-seconds and limit must be positive")
        now = timezone.now()
        lease_until = now + timedelta(seconds=lease_seconds)
        with transaction.atomic():
            set_tenant_context(connection, org_id)
            due_jobs = list(
                DurableJob.objects.select_for_update(skip_locked=True)
                .filter(
                    Q(status=DurableJobStatus.PENDING, next_run_at__lte=now)
                    | Q(status=DurableJobStatus.LEASED, lease_until__lte=now),
                    organization_id=org_id,
                )
                .order_by("next_run_at", "id")[:limit]
            )
            for job in due_jobs:
                job.status = DurableJobStatus.LEASED
                job.lease_owner = str(options["lease_owner"])
                job.lease_until = lease_until
                job.attempts += 1
                job.save(update_fields=["status", "lease_owner", "lease_until", "attempts", "updated_at"])
        self.stdout.write(f"claimed={len(due_jobs)}")
