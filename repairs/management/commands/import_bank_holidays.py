"""Load bank holidays from the official GOV.UK list.

    python manage.py import_bank_holidays                 # download from GOV.UK
    python manage.py import_bank_holidays --file bh.json  # use a saved copy

Only adds missing days; existing rows (including days a manager added by hand)
are never deleted. Northern Ireland is skipped because the app only supports
England and Scotland rules.
"""
import json
from datetime import date
from urllib.request import urlopen

from django.core.management.base import BaseCommand, CommandError

from repairs.models import REGION_CHOICES, BankHoliday

GOV_UK_URL = 'https://www.gov.uk/bank-holidays.json'


def import_holidays(data):
    """Add holidays from GOV.UK-format data. Returns how many rows were added."""
    added = 0
    for region, _label in REGION_CHOICES:
        division = data.get(region)
        if not division:
            continue
        for event in division.get('events', []):
            _, created = BankHoliday.objects.get_or_create(
                date=date.fromisoformat(event['date']),
                region=region,
                defaults={'name': event['title'][:100]},
            )
            if created:
                added += 1
    return added


class Command(BaseCommand):
    help = 'Import England and Wales and Scotland bank holidays from GOV.UK'

    def add_arguments(self, parser):
        parser.add_argument('--file', help='Path to a saved copy of bank-holidays.json')

    def handle(self, *args, **options):
        try:
            if options['file']:
                with open(options['file'], encoding='utf-8') as handle:
                    data = json.load(handle)
            else:
                with urlopen(GOV_UK_URL, timeout=20) as response:
                    data = json.load(response)
        except (OSError, ValueError) as error:
            raise CommandError(f'Could not read bank holidays: {error}')

        added = import_holidays(data)
        self.stdout.write(f'{added} bank holiday(s) added.')
