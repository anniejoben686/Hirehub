
from django.core.management.base import BaseCommand
from django.utils import timezone

from jobs.models import Job


class Command(BaseCommand):

    help = "Automatically close jobs after their deadline."

    def handle(self, *args, **options):

        today = timezone.localdate()

        expired_jobs = Job.objects.filter(
            status=Job.Status.PUBLISHED,
            deadline__lt=today
        )

        count = expired_jobs.count()

        expired_jobs.update(
            status=Job.Status.CLOSED,
            updated_at=timezone.now()
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"{count} expired job(s) closed successfully."
            )
        )
