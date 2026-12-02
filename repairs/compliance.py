"""Compliance and deadline management (Django side).

repairs/deadlines.py does the pure date maths. This module connects it to the
database: it picks the active rule set, loads the right bank holiday calendar,
stores deadlines on cases and works out whether each case is on track.
"""
from dataclasses import dataclass, field

from django.utils import timezone

from . import deadlines
from .models import REGION_CHOICES, BankHoliday, Case, DeadlineHistory, DeadlineRule, Report, RuleSet

# Used only when NO rule set is active. These are the numbers the project used
# before rule sets existed (weekends skipped, no bank holidays).
# DEMONSTRATION ONLY: they are not taken from legislation.
FALLBACK_WORKING_DAYS = {
    'emergency': 1,
    'significant': 5,
    'routine': 10,
}
FALLBACK_LABEL = 'Built-in fallback rule (demonstration only)'

# How close to the deadline a case counts as "at risk".
DEFAULT_AT_RISK_WORKING_DAYS = 2
DEFAULT_AT_RISK_HOURS = 6


@dataclass
class ChosenRule:
    """The rule that applies to one severity, ready to calculate a deadline."""
    unit: str
    period: int
    label: str
    region: str = ''                    # '' means: no bank holiday calendar
    rule_set: RuleSet = None
    holidays: set = field(default_factory=set)


def get_active_rule_set():
    return RuleSet.objects.filter(is_active=True).first()


def holidays_for(region):
    """All non-working days for a region, as a set of dates."""
    if not region:
        return set()
    return set(BankHoliday.objects.filter(region=region).values_list('date', flat=True))


def region_of(rule_set):
    """Which holiday calendar a rule set uses (England and Wales or Scotland)."""
    return rule_set.region


def choose_rule(severity, rule_set=None):
    """Find the deadline rule for a severity in the active rule set.

    Falls back to FALLBACK_WORKING_DAYS when there is no active rule set,
    or when the active rule set has no rule for this severity.
    """
    if rule_set is None:
        rule_set = get_active_rule_set()
    if rule_set is not None:
        rule = rule_set.deadline_rules.filter(severity=severity).first()
        if rule is not None:
            region = region_of(rule_set)
            return ChosenRule(
                unit=rule.unit,
                period=rule.period,
                label=f'{rule_set.name}: {severity} = {rule.describe()}',
                region=region,
                rule_set=rule_set,
                holidays=holidays_for(region),
            )
    period = FALLBACK_WORKING_DAYS[severity]
    return ChosenRule(
        unit=deadlines.WORKING_DAYS,
        period=period,
        label=f'{FALLBACK_LABEL}: {severity} = {deadlines.describe_rule(deadlines.WORKING_DAYS, period)}',
    )


def assign_deadline(case, reason, user=None):
    """Calculate the case's deadline from its report time and save it.

    Also adds a DeadlineHistory row, so if the deadline is ever recalculated
    the earlier deadline is still on record.
    """
    rule = choose_rule(case.report.severity)
    deadline_at = deadlines.calculate_deadline(
        case.report.created_at, rule.unit, rule.period, rule.holidays,
    )
    case.deadline_at = deadline_at
    case.deadline = deadlines.local_date(deadline_at)
    case.deadline_unit = rule.unit
    case.deadline_period = rule.period
    case.rule_label = rule.label[:200]
    case.rule_region = rule.region
    case.rule_set = rule.rule_set
    case.save()
    DeadlineHistory.objects.create(
        case=case,
        deadline_at=deadline_at,
        rule_label=case.rule_label,
        reason=reason[:200],
        changed_by=user,
    )
    return case


def effective_deadline_at(case):
    """The exact deadline. Older cases only have a date: use the end of that day."""
    if case.deadline_at is not None:
        return case.deadline_at
    if case.deadline is not None:
        return deadlines.end_of_day(case.deadline)
    return None


def case_state(case, now=None, holidays=None):
    """Compliance state of one case: on_track, at_risk, overdue, met, missed..."""
    if now is None:
        now = timezone.now()
    if holidays is None:
        holidays = holidays_for(case.rule_region)
    # Each rule set can say how close to the deadline counts as "at risk".
    rule_set = case.rule_set
    return deadlines.deadline_state(
        effective_deadline_at(case),
        case.deadline_unit or deadlines.WORKING_DAYS,
        now,
        is_completed=(case.status == 'completed'),
        completed_at=case.completed_at,
        holidays=holidays,
        at_risk_working_days=rule_set.at_risk_working_days if rule_set else DEFAULT_AT_RISK_WORKING_DAYS,
        at_risk_hours=rule_set.at_risk_hours if rule_set else DEFAULT_AT_RISK_HOURS,
    )


def activate_rule_set(rule_set):
    """Make this the only active rule set. Existing case deadlines are kept."""
    rule_set.is_active = True
    rule_set.save()  # RuleSet.save() switches every other rule set off


def calendar_summary():
    """How far each bank holiday calendar goes, shown on the rules page."""
    summary = []
    for region, label in REGION_CHOICES:
        days = BankHoliday.objects.filter(region=region)
        first = days.order_by('date').first()
        last = days.order_by('-date').first()
        summary.append({
            'label': label,
            'count': days.count(),
            'first': first.date if first else None,
            'last': last.date if last else None,
        })
    return summary


def annotate_cases(cases, now=None):
    """Add `compliance` and `compliance_label` to every case in a list.

    Holiday calendars are loaded once per region instead of once per case.
    """
    if now is None:
        now = timezone.now()
    calendars = {}
    for case in cases:
        if case.rule_region not in calendars:
            calendars[case.rule_region] = holidays_for(case.rule_region)
        case.compliance = case_state(case, now, calendars[case.rule_region])
        case.compliance_label = deadlines.STATE_LABELS[case.compliance]
    return cases


# ---------------------------------------------------------------------------
# Dashboard and report helpers
# ---------------------------------------------------------------------------

NO_REGION = 'none'   # filter value for cases calculated with the fallback rule


def filter_cases(queryset, filters):
    """Apply the dashboard filters (reported date range, status, severity, region).

    `filters` is the cleaned_data of DashboardFilterForm; empty values are ignored.
    """
    if filters.get('date_from'):
        queryset = queryset.filter(report__created_at__date__gte=filters['date_from'])
    if filters.get('date_to'):
        queryset = queryset.filter(report__created_at__date__lte=filters['date_to'])
    if filters.get('status'):
        queryset = queryset.filter(status=filters['status'])
    if filters.get('severity'):
        queryset = queryset.filter(report__severity=filters['severity'])
    if filters.get('region') == NO_REGION:
        queryset = queryset.filter(rule_region='')
    elif filters.get('region'):
        queryset = queryset.filter(rule_region=filters['region'])
    return queryset


def percent(part, whole):
    """Whole-number percentage, or None when there is nothing to divide by."""
    if not whole:
        return None
    return round(100 * part / whole)


def summarise(cases):
    """Compliance counts for a list of cases that went through annotate_cases()."""
    def count(state):
        return sum(1 for case in cases if case.compliance == state)

    completed = sum(1 for case in cases if case.status == 'completed')
    met = count(deadlines.MET)
    missed = count(deadlines.MISSED)
    return {
        'total': len(cases),
        'completed': completed,
        'outstanding': len(cases) - completed,
        'overdue': count(deadlines.OVERDUE),
        'at_risk': count(deadlines.AT_RISK),
        'on_track': count(deadlines.ON_TRACK),
        'met': met,
        'missed': missed,
        'completed_unknown': count(deadlines.COMPLETED),
        # On-time % only counts completed cases whose completion time is known.
        'on_time_pct': percent(met, met + missed),
    }


def dashboard_stats(cases):
    """Everything the manager dashboard shows, from annotated cases."""
    overall = summarise(cases)

    by_status = []
    for key, label in Case.STATUS_CHOICES:
        number = sum(1 for case in cases if case.status == key)
        by_status.append({'key': key, 'label': label, 'count': number,
                          'pct': percent(number, len(cases)) or 0})

    by_outcome = []
    for key in (deadlines.ON_TRACK, deadlines.AT_RISK, deadlines.OVERDUE,
                deadlines.MET, deadlines.MISSED, deadlines.COMPLETED):
        number = sum(1 for case in cases if case.compliance == key)
        by_outcome.append({'key': key, 'label': deadlines.STATE_LABELS[key], 'count': number,
                           'pct': percent(number, len(cases)) or 0})

    by_severity = []
    for key, label in Report.SEVERITY_CHOICES:
        group = [case for case in cases if case.report.severity == key]
        by_severity.append({'key': key, 'label': label, **summarise(group)})

    by_region = []
    for key, label in REGION_CHOICES:
        group = [case for case in cases if case.rule_region == key]
        by_region.append({'key': key, 'label': label, **summarise(group)})
    fallback_group = [case for case in cases if not case.rule_region]
    if fallback_group:
        by_region.append({'key': NO_REGION, 'label': 'Fallback rule (no region)',
                          **summarise(fallback_group)})

    return {
        **overall,
        'by_status': by_status,
        'by_outcome': by_outcome,
        'by_severity': by_severity,
        'by_region': by_region,
    }


# ---------------------------------------------------------------------------
# CSV compliance report
# ---------------------------------------------------------------------------

CSV_HEADER = [
    'Case reference', 'Report ID', 'Reported at', 'Severity', 'Status',
    'Bank holiday calendar', 'Rule applied', 'Demonstration-only rule', 'Deadline',
    'Completed at', 'Compliance outcome', 'Contractor', 'Description',
]


def safe_csv_value(value):
    """Stop spreadsheet formula injection: text starting with = + - @ is
    prefixed with an apostrophe so Excel shows it as plain text."""
    text = '' if value is None else str(value)
    if text and text[0] in ('=', '+', '-', '@', '\t', '\r'):
        return "'" + text
    return text


def _format_time(moment):
    if moment is None:
        return ''
    return timezone.localtime(moment).strftime('%Y-%m-%d %H:%M')


def demonstration_rules():
    """Set of (rule_set_id, severity) pairs whose rule is demonstration-only."""
    return set(
        DeadlineRule.objects.filter(is_demonstration=True).values_list('rule_set_id', 'severity')
    )


def csv_rows(cases):
    """Yield the header and one row per case (cases must be annotated)."""
    demo = demonstration_rules()
    region_labels = dict(REGION_CHOICES)
    yield CSV_HEADER
    for case in cases:
        if case.rule_set_id:
            is_demo = (case.rule_set_id, case.report.severity) in demo
        else:
            # No rule set recorded: the fallback rule (or a manual/older deadline).
            is_demo = case.rule_label.startswith(FALLBACK_LABEL)
        row = [
            f'Case #{case.id}',
            case.report.id,
            _format_time(case.report.created_at),
            case.report.get_severity_display(),
            case.get_status_display(),
            region_labels.get(case.rule_region, 'None (weekends only)'),
            case.rule_label,
            'Yes' if is_demo else 'No',
            _format_time(effective_deadline_at(case)),
            _format_time(case.completed_at),
            case.compliance_label,
            case.contractor.username if case.contractor else '',
            case.report.description[:200],
        ]
        yield [safe_csv_value(value) for value in row]
