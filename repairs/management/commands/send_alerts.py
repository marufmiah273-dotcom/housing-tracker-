import logging

from django.core.management.base import BaseCommand

from repairs import compliance
from repairs.notifications import notify_case_alert
from repairs.models import Case

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = (
        'Create preference-aware in-app and email alerts for at-risk and overdue cases. '
        'Safe to run repeatedly (for example every hour from Windows Task Scheduler): '
        'each case gets each alert type only once per recipient.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run', action='store_true',
            help='List the cases that would be alerted without sending anything.',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        cases = Case.objects.exclude(status='completed').select_related(
            'report', 'report__tenant', 'contractor', 'rule_set'
        ).order_by('deadline_at', 'deadline', 'id')
        count = 0
        failed = 0
        for case in cases:
            # Member 2's deadline engine decides the state (hours, working
            # days and bank holidays are all handled in compliance.py).
            state = compliance.case_state(case)
            if state not in ('overdue', 'at_risk'):
                continue
            alert = 'OVERDUE' if state == 'overdue' else 'AT RISK'
            if dry_run:
                self.stdout.write(f'Would alert case #{case.pk}: {alert}')
                count += 1
                continue
            try:
                notify_case_alert(case, alert)
            except Exception:
                # One broken case must not stop alerts for every other case.
                failed += 1
                logger.exception('Deadline alert failed for case_id=%s', case.pk)
                self.stderr.write(f'Alert failed for case #{case.pk}; see the log for details.')
                continue
            count += 1
        prefix = 'Dry run: ' if dry_run else ''
        self.stdout.write(self.style.SUCCESS(f'{prefix}Processed {count} at-risk/overdue case(s).'))
        if failed:
            self.stdout.write(self.style.WARNING(f'{failed} case(s) failed and will be retried next run.'))
