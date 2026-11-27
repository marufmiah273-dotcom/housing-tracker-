"""Repair workflow: which status changes are allowed and who may make them.

    reported --assign--> assigned --start--> in_progress --finish--> completed
                            ^  |                  |
                            +--+  reassign  <-----+

* Housing officers and managers assign (and reassign) contractors.
* Only the contractor assigned to the case may start or complete it.
* A completed case is final in the normal pages. (Django admin is a
  superuser override; changes made there are still written to the audit log.)

Every change goes through change_status(), which records the audit log entries.
"""
from django.db import transaction
from django.utils import timezone

from . import compliance, deadlines
from .models import AuditLog, Case

STAFF_GROUPS = ['Housing Officer', 'Manager']
CONTRACTOR_GROUP = 'Contractor'

# current status -> statuses it may move to
TRANSITIONS = {
    'reported': ['assigned'],
    'assigned': ['assigned', 'in_progress'],    # assigned -> assigned means reassign
    'in_progress': ['assigned', 'completed'],   # in_progress -> assigned means reassign
    'completed': [],                            # final
}

# new status -> user groups allowed to set it
WHO_MAY_SET = {
    'assigned': STAFF_GROUPS,
    'in_progress': [CONTRACTOR_GROUP],
    'completed': [CONTRACTOR_GROUP],
}

STATUS_LABELS = dict(Case.STATUS_CHOICES)


class TransitionError(Exception):
    """A status change that is not allowed. The message is shown to the user."""


def _groups(user):
    return set(user.groups.values_list('name', flat=True))


def check_transition(case, new_status, user):
    """Raise TransitionError if `user` may not move `case` to `new_status`."""
    if new_status not in TRANSITIONS:
        raise TransitionError(f'"{new_status}" is not a valid status.')
    if new_status not in TRANSITIONS[case.status]:
        raise TransitionError(
            f'A case cannot go from {STATUS_LABELS[case.status]} to {STATUS_LABELS[new_status]}.'
        )
    if not _groups(user) & set(WHO_MAY_SET[new_status]):
        raise TransitionError(f'You are not allowed to set a case to {STATUS_LABELS[new_status]}.')
    if new_status in ('in_progress', 'completed') and case.contractor_id != user.id:
        raise TransitionError('Only the contractor assigned to this case can update it.')


def allowed_next_statuses(case, user):
    """The statuses this user could move the case to right now."""
    allowed = []
    for new_status in TRANSITIONS[case.status]:
        try:
            check_transition(case, new_status, user)
        except TransitionError:
            continue
        allowed.append(new_status)
    return allowed


def change_status(case, new_status, user, contractor=None):
    """Validate and apply a status change, and write the audit log.

    `contractor` is required when new_status is 'assigned'.
    The case row is locked while it changes (select_for_update), so two people
    updating the same case at the same moment cannot both succeed.
    """
    with transaction.atomic():
        locked = Case.objects.select_for_update().get(pk=case.pk)
        check_transition(locked, new_status, user)
        old_status = locked.status

        if new_status == 'assigned':
            if contractor is None:
                raise TransitionError('Choose a contractor.')
            locked.contractor = contractor
        if new_status == 'completed':
            locked.completed_at = timezone.now()
        locked.status = new_status
        locked.save()

        # These exact wordings are also used by signals.py for notifications.
        if new_status == 'assigned':
            action = f'Assigned to {contractor.username}'
            if old_status != 'reported':
                action += f' (was {STATUS_LABELS[old_status]})'
        else:
            action = f'Status changed to {new_status}'
        AuditLog.objects.create(case=locked, user=user, action=action[:200])

        if new_status == 'completed':
            state = compliance.case_state(locked)
            finished = timezone.localtime(locked.completed_at)
            AuditLog.objects.create(
                case=locked,
                user=user,
                action=f'Completed {finished:%d %b %Y at %H:%M}: {deadlines.STATE_LABELS[state]}'[:200],
            )

    # Copy the saved values back onto the object the caller is holding.
    case.status = locked.status
    case.contractor = locked.contractor
    case.completed_at = locked.completed_at
    return case
