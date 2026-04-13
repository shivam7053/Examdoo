"""
Management command: retry failed or stuck upload jobs.

Usage:
    python manage.py retry_upload_jobs            # retry all failed/stuck jobs
    python manage.py retry_upload_jobs --id 42   # retry a specific job
    python manage.py retry_upload_jobs --list     # list all jobs and their status
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta


class Command(BaseCommand):
    help = 'Retry failed or stuck bulk-upload parsing jobs'

    def add_arguments(self, parser):
        parser.add_argument(
            '--id', type=int, dest='job_id',
            help='Retry a specific job by ID',
        )
        parser.add_argument(
            '--list', action='store_true',
            help='List all upload jobs and their current status',
        )
        parser.add_argument(
            '--stuck-minutes', type=int, default=10,
            help='Consider jobs stuck if parsing > N minutes (default: 10)',
        )

    def handle(self, *args, **options):
        from uploader.models import UploadJob
        from uploader.tasks import launch_parse_job

        if options['list']:
            jobs = UploadJob.objects.all().order_by('-created_at')[:30]
            if not jobs:
                self.stdout.write('No upload jobs found.')
                return
            self.stdout.write(
                self.style.HTTP_INFO(
                    f"\n{'ID':>5}  {'Status':<12}  {'Parsed':>6}  {'Imported':>8}  {'File'}"
                )
            )
            self.stdout.write('─' * 70)
            for j in jobs:
                color = (
                    self.style.SUCCESS if j.status == 'done'
                    else self.style.ERROR if j.status == 'error'
                    else self.style.WARNING if j.status == 'review'
                    else str
                )
                self.stdout.write(
                    f"{j.id:>5}  {j.status:<12}  {j.total_parsed:>6}  "
                    f"{j.total_imported:>8}  {j.file_name}"
                )
            return

        if options['job_id']:
            try:
                job = UploadJob.objects.get(id=options['job_id'])
            except UploadJob.DoesNotExist:
                self.stderr.write(self.style.ERROR(f"Job #{options['job_id']} not found."))
                return
            self.stdout.write(f"Retrying job #{job.id} ({job.file_name})…")
            job.status = 'pending'
            job.error_message = ''
            job.save(update_fields=['status', 'error_message'])
            launch_parse_job(job.id)
            self.stdout.write(self.style.SUCCESS(f"Job #{job.id} queued for re-parsing."))
            return

        # Retry all failed + stuck-parsing jobs
        cutoff = timezone.now() - timedelta(minutes=options['stuck_minutes'])

        failed = UploadJob.objects.filter(status='error')
        stuck  = UploadJob.objects.filter(status='parsing', updated_at__lt=cutoff)

        total = failed.count() + stuck.count()

        if total == 0:
            self.stdout.write(self.style.SUCCESS('No failed or stuck jobs found.'))
            return

        self.stdout.write(
            f"Found {failed.count()} failed, {stuck.count()} stuck jobs. Retrying…"
        )

        for job in list(failed) + list(stuck):
            self.stdout.write(f"  → Job #{job.id} ({job.file_name})")
            job.status = 'pending'
            job.error_message = ''
            job.save(update_fields=['status', 'error_message'])
            launch_parse_job(job.id)

        self.stdout.write(self.style.SUCCESS(f"\n{total} job(s) queued for re-parsing."))
