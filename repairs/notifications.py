from django.contrib.auth.models import User
from django.core.mail import send_mail

from .models import Case, Report

STAFF_GROUPS = ['Housing Officer', 'Manager']


def _find(args, kwargs, model):
    """Finds a Case or Report in whatever arguments views.py passes."""
    for value in list(args) + list(kwargs.values()):
        if isinstance(value, model):
            return value
    return None


def _address(user):
    return user.email or f'{user.username}@example.com'


def _wants_email(user):
    profile = getattr(user, 'profile', None)
    return profile is None or profile.email_updates


def _send(subject, body, users):
    people = [u for u in users if u is not None and _wants_email(u)]
    if not people:
        return
    # Email backend is console in settings.py, so this prints in the terminal.
    send_mail(subject, body, None, [_address(u) for u in people], fail_silently=True)


def notify_report_submitted(*args, **kwargs):
    """Confirmation email to the tenant, and a heads-up email to staff if there are any."""
    report = _find(args, kwargs, Report)
    if report is None:
        case = _find(args, kwargs, Case)
        report = case.report if case else None
    if report is None:
        return
    _send(
        f'Your repair report #{report.id} was received',
        f'Thank you. We received your {report.severity} report: {report.description}',
        [report.tenant],
    )
    staff = list(User.objects.filter(groups__name__in=STAFF_GROUPS, is_active=True).distinct())
    _send(
        f'New {report.severity} repair report #{report.id}',
        f'{report.tenant.username} reported: {report.description}',
        staff,
    )


def notify_assigned(*args, **kwargs):
    """Email the tenant and the contractor when a case is assigned."""
    case = _find(args, kwargs, Case)
    if case is None:
        return
    body = (
        f'Case #{case.id} ({case.report.severity}) is assigned to '
        f'{case.contractor.username if case.contractor else "a contractor"}. '
        f'Deadline: {case.deadline}.'
    )
    _send(f'Case #{case.id} assigned', body, [case.report.tenant, case.contractor])