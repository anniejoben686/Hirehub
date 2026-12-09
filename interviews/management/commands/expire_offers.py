
from django.core.management.base import BaseCommand
from django.utils import timezone

from interviews.models import Offer


class Command(BaseCommand):

    help = "Expire all pending offers whose expiry time has passed"

    def handle(self, *args, **options):

        expired_count = Offer.objects.filter(
            status="Pending",
            expires_at__lte=timezone.now()
        ).update(status="Expired")

        self.stdout.write(
            self.style.SUCCESS(
                f"{expired_count} offer(s) expired successfully."
            )
        )
