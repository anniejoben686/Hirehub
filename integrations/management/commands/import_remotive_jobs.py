from django.core.management.base import BaseCommand, CommandError

from integrations.services import import_remotive_jobs


class Command(BaseCommand):
    help = "Import remote jobs from Remotive into ExternalJob."

    def add_arguments(self, parser):
        parser.add_argument("--category", help="Optional Remotive job category.")
        parser.add_argument("--limit", type=int, default=50, help="Maximum number of jobs to request (1-100).")

    def handle(self, *args, **options):
        limit = options["limit"]
        if not 1 <= limit <= 100:
            raise CommandError("--limit must be between 1 and 100.")
        try:
            result = import_remotive_jobs(category=options["category"], limit=limit)
        except Exception as exc:
            raise CommandError(f"Remotive import failed: {exc}") from exc
        self.stdout.write(self.style.SUCCESS(
            f"Imported {result['imported']} jobs; skipped {result['skipped']} of {result['total_received']} received."
        ))
