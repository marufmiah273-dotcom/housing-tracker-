from datetime import date

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from repairs.models import Case
from repairs.notifications import notify
from repairs.utils import add_working_days
from repairs.views import AT_RISK_DAYS, get_alert


class Command(BaseCommand):
    help = 'Email housing officers and managers about overdue and at-risk cases'

    def handle(self, *args, **options):
        today = date.today()
        risk_date = add_working_days(today, AT_RISK_DAYS)

        lines = []
        cases = Case.objects.select_related('report', 'contractor').order_by('deadline')
        for case in cases:
            alert = get_alert(case, today, risk_date)
            if alert:
                lines.append(
                    f'Case #{case.id} | {alert} | deadline {case.deadline} | {case.report.description}'
                )

        if not lines:
            self.stdout.write('No overdue or at-risk cases.')
            return

        staff = User.objects.filter(
            groups__name__in=['Housing Officer', 'Manager']
        ).distinct()
        notify('Case alerts: overdue and at-risk', '\n'.join(lines), [u.email for u in staff])
        self.stdout.write(f'Alert sent with {len(lines)} case(s).')