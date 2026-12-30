# run_worker_once.py - Claims, executes, and finalizes due durable jobs for a tenant safely.
from collections.abc import Callable
from datetime import timedelta
from uuid import UUID

from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.db.models import F, Q
from django.utils import timezone

from apps.posting.models import DurableJob, DurableJobStatus
from common.db.tenant_context import set_tenant_context

JOB_HANDLERS: dict[str, Callable[[DurableJob], None]] = {
    "noop": lambda _job: None,
}


def process_claimed_job(job: DurableJob, handlers: dict[str, Callable[[DurableJob], None]] | None = None) -> str:
    registry = JOB_HANDLERS if handlers is None else handlers
    now = timezone.now()
    handler = registry.get(job.job_type)
    if handler is None:
        job.status = DurableJobStatus.FAILED
        job.last_error_code = "unknown_job_type"
        job.lease_owner = None
        job.lease_until = None
        job.completed_at = now
        job.save(
            update_fields=[
                "status",
                "last_error_code",
                "lease_owner",
                "lease_until",
                "completed_at",
                "updated_at",
            ]
        )
        return DurableJobStatus.FAILED
    try:
        if getattr(connection, "in_atomic_block", False):
            with transaction.atomic():
                handler(job)
        else:
            handler(job)
    except Exception as exc:  # noqa: BLE001
        job.last_error_code = type(exc).__name__[:80]
        job.lease_owner = None
        job.lease_until = None
        if job.attempts >= job.max_attempts:
            job.status = DurableJobStatus.FAILED
            job.completed_at = now
        else:
            job.status = DurableJobStatus.PENDING
            job.next_run_at = now + timedelta(seconds=min(300, 10 * job.attempts))
        job.save(
            update_fields=[
                "status",
                "last_error_code",
                "next_run_at",
                "lease_owner",
                "lease_until",
                "completed_at",
                "updated_at",
            ]
        )
        return job.status
    job.status = DurableJobStatus.DONE
    job.lease_owner = None
    job.lease_until = None
    job.completed_at = now
    job.save(update_fields=["status", "lease_owner", "lease_until", "completed_at", "updated_at"])
    return DurableJobStatus.DONE


class Command(BaseCommand):
    help = "Claim and execute one batch of due durable jobs for an organization."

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
            expired_failed = DurableJob.objects.filter(
                organization_id=org_id,
                status=DurableJobStatus.LEASED,
                lease_until__lte=now,
                attempts__gte=F("max_attempts"),
            ).update(
                status=DurableJobStatus.FAILED,
                last_error_code="lease_exceeded",
                lease_owner=None,
                lease_until=None,
                completed_at=now,
                updated_at=now,
            )
            due_jobs = list(
                DurableJob.objects.select_for_update(skip_locked=True)
                .filter(
                    Q(status=DurableJobStatus.PENDING, next_run_at__lte=now)
                    | Q(status=DurableJobStatus.LEASED, lease_until__lte=now),
                    organization_id=org_id,
                    attempts__lt=F("max_attempts"),
                )
                .order_by("next_run_at", "id")[:limit]
            )
            for job in due_jobs:
                job.status = DurableJobStatus.LEASED
                job.lease_owner = str(options["lease_owner"])
                job.lease_until = lease_until
                job.attempts += 1
                job.save(update_fields=["status", "lease_owner", "lease_until", "attempts", "updated_at"])
        done_count = 0
        failed_count = expired_failed
        for job in due_jobs:
            with transaction.atomic():
                set_tenant_context(connection, org_id)
                outcome = process_claimed_job(job)
                if outcome == DurableJobStatus.DONE:
                    done_count += 1
                elif outcome == DurableJobStatus.FAILED:
                    failed_count += 1
        self.stdout.write(f"claimed={len(due_jobs)} done={done_count} failed={failed_count}")
