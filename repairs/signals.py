from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import AuditLog, Notification

STAFF_GROUPS = ['Housing Officer', 'Manager']


def _staff():
    return User.objects.filter(groups__name__in=STAFF_GROUPS, is_active=True).distinct()


@receiver(post_save, sender=AuditLog)
def notify_from_audit_log(sender, instance, created, **kwargs):
    """Every audit log entry can create in-app notifications for the right people."""
    if not created:
        return
    case = instance.case
    report = case.report
    action = instance.action

    if action.startswith('Report submitted'):
        recipients = list(_staff())
        message = f'New {report.severity} report #{report.id} needs assigning.'
    elif action.startswith('Assigned to'):
        recipients = [report.tenant, case.contractor]
        message = f'Case #{case.id}: {action}.'
    elif action.startswith('Status changed to'):
        recipients = [report.tenant]
        if 'completed' in action:
            recipients += list(_staff())
        message = f'Case #{case.id}: {action}.'
    else:
        return

    seen = set()
    for user in recipients:
        if user is None or user.id in seen or user.id == instance.user_id:
            continue
        profile = getattr(user, 'profile', None)
        if profile is not None and not profile.app_alerts:
            continue
        seen.add(user.id)
        Notification.objects.create(user=user, case=case, message=message[:255])