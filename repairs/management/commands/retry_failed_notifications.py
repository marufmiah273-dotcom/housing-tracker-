from django.core.management.base import BaseCommand

from repairs.notifications import retry_failed_email_deliveries


class Command(BaseCommand):
    help = 'Retry failed email notification deliveries without resending successful ones'

    def add_arguments(self, parser):
        parser.add_argument('--limit', type=int, default=100)

    def handle(self, *args, **options):
        limit = max(1, min(options['limit'], 1000))
        sent = retry_failed_email_deliveries(limit=limit)
        self.stdout.write(self.style.SUCCESS(f'Retried failed email notifications; {sent} delivered successfully.'))
