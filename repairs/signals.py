import logging

from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import AuditLog
from .notifications import notify_assigned, notify_status_changed

logger = logging.getLogger(__name__)


@receiver(post_save, sender=AuditLog)
def notify_from_audit_log(sender, instance, created, **kwargs):
    """Send notifications for workflow changes recorded in the audit log.

    workflow.change_status() writes "Assigned to ..." and "Status changed to
    ..." rows, so notifications are sent however the change was made (web
    page, admin action or code). Report submission is still notified by its
    view, because "Report submitted" is not a workflow change.
    """
    if not created:
        return
    try:
        if instance.action.startswith('Assigned to'):
            notify_assigned(instance.case)
            return
    except Exception:
        logger.exception('Assignment notification failed for case_id=%s', instance.case_id)
        return
    _notify_status(instance)


def _notify_status(instance):
    """Notify on status changes using the audit row as the unique event id."""
    if not instance.action.startswith('Status changed to'):
        return
    status = instance.action.replace('Status changed to', '', 1).strip()
    try:
        notify_status_changed(instance.case, status, event_key=f'audit-log:{instance.pk}')
    except Exception:
        # A notification problem must never undo the repair status change.
        # The ledger writes in notifications.py use their own savepoints, so a
        # failed notification is rolled back on its own; the error is logged.
        logger.exception('Status notification failed for case_id=%s', instance.case_id)
