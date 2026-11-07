from django.conf import settings
from django.contrib.auth.models import User
from django.core.mail import send_mail


def notify(subject, message, recipients):
    recipients = [r for r in recipients if r]
    if not recipients:
        return
    # Email pathate na parle site crash korbe na
    try:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, recipients)
    except Exception as exc:
        print(f'Email failed: {exc}')


def notify_report_submitted(case):
    report = case.report
    tenant = report.tenant
    notify(
        f'Repair report #{report.id} received',
        f'Hello {tenant.username},\n\n'
        f'We received your report: "{report.description}"\n'
        f'Severity: {report.severity}\n'
        f'Target completion date: {case.deadline}\n',
        [tenant.email],
    )

    officers = User.objects.filter(groups__name='Housing Officer').distinct()
    notify(
        f'New repair report #{report.id} ({report.severity})',
        f'A new report was submitted by {tenant.username}.\n\n'
        f'"{report.description}"\n'
        f'Deadline: {case.deadline}\n',
        [u.email for u in officers],
    )


def notify_assigned(case):
    contractor = case.contractor
    notify(
        f'Case #{case.id} assigned to you',
        f'Hello {contractor.username},\n\n'
        f'You have been assigned case #{case.id}: "{case.report.description}"\n'
        f'Severity: {case.report.severity}\n'
        f'Deadline: {case.deadline}\n',
        [contractor.email],
    )