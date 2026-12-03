"""Preference-aware, idempotent notification delivery with retryable email."""
from datetime import datetime
import hashlib
import logging

from django.conf import settings
from django.contrib.auth.models import User
from django.core.mail import EmailMessage
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone
from django.utils.dateformat import format as date_format

from .models import AlertDelivery, Case, Notification, NotificationDelivery

logger = logging.getLogger(__name__)
STAFF_GROUPS = ('Housing Officer', 'Manager')


def _profile(user):
    try:
        return user.profile
    except AttributeError:
        return None


def wants_app(user):
    profile = _profile(user)
    return profile is None or profile.app_alerts


def wants_email(user):
    profile = _profile(user)
    return bool(user.email) and (profile is None or profile.email_updates)


def _event_key(case, message, email_subject=None, email_body=None, event_key=None):
    if event_key:
        return hashlib.sha256(str(event_key).encode('utf-8')).hexdigest()
    raw = '\x1f'.join((str(case.pk if case else ''), message[:255], email_subject or '', email_body or ''))
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()


def _delivery(user, key, channel, defaults=None):
    """Get a unique delivery row safely under concurrent requests."""
    try:
        with transaction.atomic():
            row, _ = NotificationDelivery.objects.get_or_create(
                user=user, event_key=key, channel=channel, defaults={'status': 'pending', **(defaults or {})}
            )
            return row
    except IntegrityError:
        return NotificationDelivery.objects.get(user=user, event_key=key, channel=channel)


def _email_footer():
    """One generic link for every role; the notifications page then sends each
    user to the page they are allowed to see for that case."""
    site = getattr(settings, 'SITE_URL', '').rstrip('/')
    if not site:
        return ''
    return f'\n\nSign in to see the details: {site}{reverse("notifications")}'


def _send_app(user, case, message, key, title=''):
    with transaction.atomic():
        delivery = NotificationDelivery.objects.select_for_update().get(
            user=user, event_key=key, channel='app'
        )
        if delivery.status == 'sent':
            return False
        # Adopt an identical legacy in-app notification created before the
        # delivery ledger existed, rather than duplicating it after upgrade.
        existing = Notification.objects.filter(user=user, case=case, message=message[:255]).first()
        if existing:
            delivery.status = 'sent'
            delivery.sent_at = existing.created_at
            delivery.attempts += 1
            delivery.save(update_fields=['status', 'sent_at', 'attempts'])
            return False
        Notification.objects.create(user=user, case=case, title=title[:120], message=message[:255])
        delivery.status = 'sent'
        delivery.attempts += 1
        delivery.sent_at = timezone.now()
        delivery.last_error = ''
        delivery.save(update_fields=['status', 'attempts', 'sent_at', 'last_error'])
    return True


def _send_email(user, key, subject, body):
    # Keep the row lock until the send result is recorded. If the process exits
    # before commit, the transaction rolls back and the delivery remains
    # pending/failed for a later retry; concurrent callers wait and then see
    # the committed sent state. EMAIL_TIMEOUT bounds the lock duration.
    with transaction.atomic():
        delivery = NotificationDelivery.objects.select_for_update().get(
            user=user, event_key=key, channel='email'
        )
        if delivery.status == 'sent':
            return False
        delivery.attempts += 1
        try:
            # EmailMessage.send() uses the supported default non-silent API.
            sent = EmailMessage(
                subject=subject[:200], body=body, from_email=settings.DEFAULT_FROM_EMAIL,
                to=[user.email],
            ).send()
            if sent != 1:
                raise RuntimeError('Email backend did not confirm delivery.')
        except Exception as exc:
            delivery.status = 'failed'
            delivery.last_error = str(exc)[:2000]
            delivery.save(update_fields=['status', 'attempts', 'last_error'])
            logger.warning('Email notification delivery failed for user_id=%s event=%s: %s', user.pk, key[:12], exc)
            return False
        delivery.status = 'sent'
        delivery.sent_at = timezone.now()
        delivery.last_error = ''
        delivery.save(update_fields=['status', 'attempts', 'sent_at', 'last_error'])
        return True


def notify_user(user, message, case=None, *, email_subject=None, email_body=None, event_key=None,
                title=''):
    """Deliver one event per user and channel; failed email can be retried."""
    if user is None or not user.is_active:
        return False
    key = _event_key(case, message, email_subject, email_body, event_key)
    app_created = False
    if wants_app(user):
        # Bug fix (Member 3 final): the ledger row must exist before
        # _send_app() locks it; previously .get() raised DoesNotExist.
        _delivery(user, key, 'app')
        app_created = _send_app(user, case, message, key, title)
    if email_subject and wants_email(user):
        body = (email_body or message) + _email_footer()
        _delivery(user, key, 'email', {
            'email_subject': email_subject[:200], 'email_body': body,
        })
        _send_email(user, key, email_subject, body)
    return app_created


def notify_users(users, message, case=None, *, email_subject=None, email_body=None, event_key=None,
                 title=''):
    seen = set()
    created = 0
    for user in users:
        if user is None or user.pk in seen:
            continue
        seen.add(user.pk)
        created += int(notify_user(
            user, message, case, email_subject=email_subject, email_body=email_body,
            event_key=event_key, title=title,
        ))
    return created


def staff_users():
    return User.objects.filter(groups__name__in=STAFF_GROUPS, is_active=True).distinct()


def notify_report_submitted(case):
    report = case.report
    tenant_message = f'Your repair report #{report.id} was received.'
    staff_message = f'New {report.severity} report #{report.id} needs assigning.'
    notify_user(report.tenant, tenant_message, case,
                email_subject=f'Repair report #{report.id} received',
                email_body=f'Thank you. We received your report: {report.description}',
                event_key=f'case:{case.pk}:report-submitted:tenant',
                title='Report received')
    notify_users(staff_users(), staff_message, case,
                 email_subject=f'New repair report #{report.id}',
                 email_body=f'{report.tenant.username} reported: {report.description}',
                 event_key=f'case:{case.pk}:report-submitted:staff',
                 title='New repair report')

def _format_deadline(value):
    if value is None:
        return 'Not set'
    if isinstance(value, datetime):
        if timezone.is_aware(value):
            local_value = timezone.localtime(value, timezone.get_default_timezone())
            return date_format(local_value, 'j F Y, H:i T')
        return date_format(value, 'j F Y, H:i')
    return date_format(value, 'j F Y')


def notify_assigned(case):
    report = case.report
    message = f'Case #{case.id}: Assigned to {case.contractor.username if case.contractor else "a contractor"}.'
    deadline = _format_deadline(case.deadline)
    body = f'Case #{case.id} ({report.severity}) is assigned. Deadline: {deadline}.'
    notify_users([report.tenant, case.contractor], message, case,
                 email_subject=f'Case #{case.id} assigned', email_body=body,
                 event_key=f'case:{case.pk}:assigned:{case.contractor_id or "unassigned"}',
                 title='Contractor assigned')


def notify_status_changed(case, status, event_key=None):
    report = case.report
    label = dict(Case.STATUS_CHOICES).get(status, status)
    message = f'Case #{case.id}: repair status changed to {label}.'
    recipients = [report.tenant]
    if status in ('in_progress', 'completed'):
        recipients.extend(staff_users())
    title = 'Repair completed' if status == 'completed' else 'Status updated'
    notify_users(recipients, message, case,
                 email_subject=f'Case #{case.id}: {label}', email_body=message,
                 event_key=event_key or f'case:{case.pk}:status:{status}', title=title)

def notify_case_alert(case, alert):
    alert_type = 'overdue' if alert == 'OVERDUE' else 'at_risk'
    # Keep the existing case/alert marker for auditability, but never use its
    # existence to suppress retries of failed per-recipient deliveries.
    AlertDelivery.objects.get_or_create(case=case, alert_type=alert_type)
    label = 'overdue' if alert_type == 'overdue' else 'at risk'
    deadline = _format_deadline(case.deadline_at or case.deadline)
    message = f'Case #{case.id} is {label}. Deadline: {deadline}.'
    recipients = list(staff_users()) + [case.report.tenant, case.contractor]
    notify_users(recipients, message, case,
                 email_subject=f'Repair case #{case.id} is {label}', email_body=message,
                 event_key=f'case:{case.pk}:deadline-alert:{alert_type}',
                 title='Repair overdue' if alert_type == 'overdue' else 'Deadline approaching')

def retry_failed_email_deliveries(limit=100):
    """Retry persisted failed email payloads without resending successful ones."""
    rows = NotificationDelivery.objects.filter(
        channel='email', status='failed'
    ).select_related('user').order_by('created_at')[:limit]
    attempted = 0
    for row in rows:
        if not row.user.is_active or not wants_email(row.user):
            continue
        attempted += int(_send_email(
            row.user, row.event_key, row.email_subject, row.email_body
        ))
    return attempted


# ---------------------------------------------------------------------------
# Links from a notification to its repair case (Member 3)
# ---------------------------------------------------------------------------

def notification_link(note, user):
    """The page this user may open for the notification's case.

    The link depends on the user's role, and is only ever a page that already
    checks permissions itself, so a link can never grant extra access:
      * the tenant who reported it  -> My reports
      * the assigned contractor     -> Update case
      * housing officer / manager   -> Assign case
    Anything else (or no case) stays on the notifications page.
    """
    case = note.case
    if case is None:
        return reverse('notifications')
    groups = set(user.groups.values_list('name', flat=True))
    if case.report.tenant_id == user.id:
        return reverse('my_reports') + f'#case-{case.pk}'
    if 'Contractor' in groups and case.contractor_id == user.id:
        return reverse('case_update', args=[case.pk])
    if groups & set(STAFF_GROUPS):
        return reverse('case_assign', args=[case.pk])
    return reverse('notifications')
