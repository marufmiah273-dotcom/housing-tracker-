"""Deadline calculation for repair cases.

This module is plain Python on purpose: it does not import Django, so every
function can be unit tested on its own (see repairs/test_deadlines.py).
The Django-aware code that reads rule sets and bank holidays from the
database lives in repairs/compliance.py and calls the functions below.

Two kinds of deadline are supported:

* HOURS        - clock hours, weekends and bank holidays included.
                 Used for emergency hazards in England (24 hours).
* WORKING_DAYS - Monday to Friday, skipping the bank holidays (non-working
                 days) passed in. Day 1 is the first working day AFTER the
                 report, and the deadline is the end of the last working day.
"""
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

HOURS = 'hours'
WORKING_DAYS = 'working_days'

UNIT_CHOICES = [
    (WORKING_DAYS, 'Working days'),
    (HOURS, 'Hours'),
]

# UK housing law counts days in UK local time, so calendar maths is done in
# London time even though the database stores datetimes in UTC.
UK_TZ = ZoneInfo('Europe/London')

# Compliance states a case can be in.
NO_DEADLINE = 'no_deadline'
ON_TRACK = 'on_track'
AT_RISK = 'at_risk'
OVERDUE = 'overdue'
MET = 'met'                  # completed on or before the deadline
MISSED = 'missed'            # completed after the deadline
COMPLETED = 'completed'      # completed, but the completion time is unknown

STATE_LABELS = {
    NO_DEADLINE: 'No deadline',
    ON_TRACK: 'On track',
    AT_RISK: 'At risk',
    OVERDUE: 'Overdue',
    MET: 'Completed on time',
    MISSED: 'Completed late',
    COMPLETED: 'Completed (time not recorded)',
}


def is_working_day(day, holidays=()):
    """True if `day` is Monday-Friday and not in `holidays`."""
    return day.weekday() < 5 and day not in holidays


def add_working_days(start, days, holidays=()):
    """Return the date that is `days` working days after `start`.

    `start` itself is never counted: if a report arrives on Friday,
    1 working day later is Monday (or Tuesday if Monday is a bank holiday).
    """
    current = start
    added = 0
    while added < days:
        current += timedelta(days=1)
        if is_working_day(current, holidays):
            added += 1
    return current


def working_days_between(start, end, holidays=()):
    """Count working days after `start` up to and including `end`.

    Returns 0 when `end` is on or before `start`.
    """
    count = 0
    day = start
    while day < end:
        day += timedelta(days=1)
        if is_working_day(day, holidays):
            count += 1
    return count


def end_of_day(day, tz=UK_TZ):
    """The last second of `day` in UK time, as a timezone-aware datetime."""
    return datetime.combine(day, time(23, 59, 59), tzinfo=tz)


def local_date(moment, tz=UK_TZ):
    """The UK calendar date of an aware datetime."""
    return moment.astimezone(tz).date()


def calculate_deadline(reported_at, unit, period, holidays=(), tz=UK_TZ):
    """Work out when a case is due.

    reported_at: timezone-aware datetime the landlord became aware (report time).
    unit:        HOURS or WORKING_DAYS.
    period:      how many hours / working days are allowed.
    holidays:    set of dates that are not working days (ignored for HOURS).
    Returns a timezone-aware datetime.
    """
    if reported_at.tzinfo is None:
        raise ValueError('reported_at must be timezone-aware')
    if period < 0:
        raise ValueError('period cannot be negative')
    if unit == HOURS:
        # Add real elapsed hours in UTC. (Adding to a London time would use
        # wall-clock time and be an hour out on the days the clocks change.)
        return reported_at.astimezone(timezone.utc) + timedelta(hours=period)
    if unit == WORKING_DAYS:
        last_day = add_working_days(local_date(reported_at, tz), period, holidays)
        return end_of_day(last_day, tz)
    raise ValueError(f'Unknown deadline unit: {unit!r}')


def deadline_state(deadline_at, unit, now, is_completed=False, completed_at=None,
                   holidays=(), at_risk_working_days=2, at_risk_hours=6, tz=UK_TZ):
    """Classify a case as on track, at risk, overdue, met or missed.

    Open cases:
      * OVERDUE  - the deadline has passed.
      * AT_RISK  - working-day deadline: due within `at_risk_working_days`
                   working days; hourly deadline: due within `at_risk_hours`.
      * ON_TRACK - otherwise.
    Completed cases:
      * MET / MISSED - compared with the recorded completion time.
      * COMPLETED    - completed, but no completion time was recorded
                       (older cases created before completion times existed).
    """
    if deadline_at is None:
        return COMPLETED if is_completed else NO_DEADLINE

    # Compare everything in UTC so the hour when the clocks change is handled.
    deadline_at = deadline_at.astimezone(timezone.utc)
    now = now.astimezone(timezone.utc)
    if completed_at is not None:
        completed_at = completed_at.astimezone(timezone.utc)

    if is_completed:
        if completed_at is None:
            return COMPLETED
        return MET if completed_at <= deadline_at else MISSED

    if now > deadline_at:
        return OVERDUE

    if unit == HOURS:
        time_left = deadline_at - now
        if time_left <= timedelta(hours=at_risk_hours):
            return AT_RISK
        return ON_TRACK

    # Working-day deadline: compare UK calendar dates.
    risk_date = add_working_days(local_date(now, tz), at_risk_working_days, holidays)
    if local_date(deadline_at, tz) <= risk_date:
        return AT_RISK
    return ON_TRACK


def describe_rule(unit, period):
    """Human readable rule, e.g. '24 hours' or '10 working days'."""
    if unit == HOURS:
        return f'{period} hour' + ('' if period == 1 else 's')
    return f'{period} working day' + ('' if period == 1 else 's')
