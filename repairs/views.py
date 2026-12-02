import csv
import logging
import mimetypes
from math import ceil
from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Prefetch
from django.http import HttpResponse, FileResponse
from django.utils.text import get_valid_filename
from django.utils import timezone
from django.core.validators import validate_email
from django.shortcuts import get_object_or_404, render, redirect
from django.urls import reverse
from django.utils.http import urlencode
from django.views.decorators.http import require_POST

from . import compliance, deadlines, workflow
from .forms import AssignForm, DashboardFilterForm, ReportForm, StatusForm
from .models import Case, AuditLog, DeadlineRule, Notification, RuleSet, Report
from .notifications import notification_link, notify_report_submitted

logger = logging.getLogger(__name__)

# Fallback numbers used when there is no active rule set
# (the numbers now live in compliance.py; this name is kept for older code)
DEADLINE_DAYS = compliance.FALLBACK_WORKING_DAYS

# A deadline within this many working days is shown as "at risk"
AT_RISK_DAYS = 2

STATUS_STEPS = ['reported', 'assigned', 'in_progress', 'completed']


def get_deadline_days(severity):
    """Number in the rule for this severity (hours or working days)."""
    rule_set = RuleSet.objects.filter(is_active=True).first()
    if rule_set:
        rule = rule_set.deadline_rules.filter(severity=severity).first()
        if rule:
            return rule.period
    return DEADLINE_DAYS[severity]


def user_in_groups(user, names):
    return user.groups.filter(name__in=names).exists()


def may_submit_as_tenant(user):
    """Allow explicit tenants and legacy accounts with no assigned group.

    Existing installations created tenant accounts before group assignment was
    consistently enforced; ungrouped accounts retain that tenant behaviour.
    Other named application roles are not allowed to submit tenant reports.
    """
    return user.is_staff or user_in_groups(user, ['Tenant']) or not user.groups.exists()


def get_alert(case, today, risk_date):
    """Date-only alert, kept for the send_alerts command and older tests.
    Pages now use compliance.case_state(), which also handles hourly deadlines."""
    if case.status == 'completed' or case.deadline is None:
        return ''
    if case.deadline < today:
        return 'OVERDUE'
    if case.deadline <= risk_date:
        return 'AT RISK'
    return ''


def working_days_left(today, deadline):
    """Counts Monday to Friday days from today until the deadline."""
    if not deadline or deadline <= today:
        return 0
    days = 0
    day = today
    while day < deadline:
        day += timedelta(days=1)
        if day.weekday() < 5:
            days += 1
    return days


def annotate_tenant_deadlines(cases):
    """Prepare accurate deadline countdowns for tenant pages."""
    now = timezone.now()
    today = deadlines.local_date(now)
    compliance.annotate_cases(cases, now=now)
    calendars = {}

    for case in cases:
        deadline_at = compliance.effective_deadline_at(case)
        case.left = 0
        case.left_unit = 'working day'
        case.deadline_is_today = False

        if deadline_at is None:
            continue

        # Distinguish today's deadline from a future non-working day.
        case.deadline_is_today = (
            deadlines.local_date(deadline_at) == today
        )

        if case.deadline_unit == deadlines.HOURS:
            # Round partial hours upwards for the countdown display.
            seconds_left = (deadline_at - now).total_seconds()
            case.left = max(0, ceil(seconds_left / 3600))
            case.left_unit = 'hour'
        else:
            # Exclude weekends and regional bank holidays.
            if case.rule_region not in calendars:
                calendars[case.rule_region] = compliance.holidays_for(
                    case.rule_region
                )

            case.left = deadlines.working_days_between(
                today,
                deadlines.local_date(deadline_at),
                calendars[case.rule_region],
            )

    return cases


@login_required
def home(request):
    today = date.today()
    my_cases = list(
        Case.objects.filter(report__tenant=request.user)
        .select_related('report', 'contractor')
        .order_by('-report__created_at')
    )
    latest = my_cases[0] if my_cases else None
    if latest:
        annotate_tenant_deadlines([latest])
        latest.step = STATUS_STEPS.index(latest.status)
    groups = request.user.groups.values_list('name', flat=True)
    return render(request, 'home.html', {
        'groups': groups,
        'is_staff_role': user_in_groups(request.user, ['Housing Officer', 'Manager']),
        'is_contractor': user_in_groups(request.user, ['Contractor']),
        'is_manager': user_in_groups(request.user, ['Manager']),
        'is_tenant_role': 'Tenant' in set(groups) or (not request.user.groups.exists() and not request.user.is_staff),
        'today': today,
        'my_total': len(my_cases),
        'my_active': sum(1 for c in my_cases if c.status != 'completed'),
        'my_done': sum(1 for c in my_cases if c.status == 'completed'),
        'latest': latest,
        'last_note': Notification.objects.filter(user=request.user).first(),
    })


@login_required
def report_create(request):
    if not may_submit_as_tenant(request.user):
        raise PermissionDenied
    if request.method == 'POST':
        form = ReportForm(request.POST, request.FILES)
        if form.is_valid():
            report = form.save(commit=False)
            report.tenant = request.user
            report.save()

            # The deadline comes from the active England/Scotland rule set
            # (see compliance.py) and is recorded in the deadline history.
            case = compliance.assign_deadline(
                Case(report=report),
                reason='Deadline set when the report was submitted',
                user=request.user,
            )
            AuditLog.objects.create(
                case=case,
                user=request.user,
                action='Report submitted',
            )
            try:
                notify_report_submitted(case)
            except Exception:
                # The report is already saved; a notification problem must not
                # show the tenant an error page for a report that was received.
                logger.exception('Report notification failed for case_id=%s', case.pk)
            return redirect('report_done')
    else:
        form = ReportForm()
    return render(request, 'report_form.html', {'form': form})


@login_required
def report_done(request):
    if not may_submit_as_tenant(request.user):
        raise PermissionDenied
    return render(request, 'report_done.html')


@login_required
def my_reports(request):
    """A tenant sees their own reports with progress, deadline countdown and history."""
    if not may_submit_as_tenant(request.user):
        raise PermissionDenied
    logs = Prefetch(
        'auditlog_set',
        queryset=AuditLog.objects.select_related('user').order_by('timestamp'),
    )
    cases = list(
        Case.objects.filter(report__tenant=request.user)
        .select_related('report', 'contractor')
        .prefetch_related(logs)
        .order_by('-report__created_at')
    )
    today = date.today()
    annotate_tenant_deadlines(cases)
    for case in cases:
        case.step = STATUS_STEPS.index(case.status)
    return render(request, 'my_reports.html', {'cases': cases, 'today': today})


@login_required
@require_POST
def case_feedback(request, case_id):
    """Tenant rates a completed repair (POST only: it changes data)."""
    case = get_object_or_404(Case, id=case_id, report__tenant=request.user)
    if request.method == 'POST' and case.status == 'completed':
        try:
            rating = int(request.POST.get('rating', ''))
        except ValueError:
            rating = 0
        if 1 <= rating <= 5:
            case.rating = rating
            case.feedback = request.POST.get('feedback', '').strip()[:1000]
            case.save()
            AuditLog.objects.create(case=case, user=request.user, action=f'Tenant rated the repair {rating}/5')
    return redirect('my_reports')


@login_required
def my_report_pdf(request, case_id):
    """A tenant downloads a PDF copy of their own report."""
    from .pdf import build_case_pdf

    case = get_object_or_404(
        Case.objects.select_related('report', 'report__tenant', 'contractor'),
        id=case_id,
        report__tenant=request.user,
    )
    logs = list(case.auditlog_set.select_related('user').order_by('timestamp'))
    response = HttpResponse(build_case_pdf(case, logs), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="report-{case.report.id}.pdf"'
    response['X-Content-Type-Options'] = 'nosniff'
    response['Cache-Control'] = 'private, no-store'
    return response


@login_required
def profile(request):
    """Contact details and notification settings."""
    from .models import Profile

    prof, _ = Profile.objects.get_or_create(user=request.user)

    # Match the Home page's tenant role rules.
    # Legacy ungrouped non-staff accounts retain tenant behaviour.
    is_tenant_role = (
        user_in_groups(request.user, ['Tenant'])
        or (
            not request.user.groups.exists()
            and not request.user.is_staff
        )
    )

    saved = False
    error = ''

    if request.method == 'POST':
        email = request.POST.get('email', '').strip()[:254]

        try:
            if email:
                validate_email(email)
        except ValidationError:
            error = 'Enter a valid email address or leave the field blank.'

        if not error:
            request.user.email = email
            request.user.save(update_fields=['email'])

            prof.phone = request.POST.get('phone', '').strip()[:30]

            # Only tenant accounts can update tenant-specific fields.
            # Preserve existing values for other roles.
            if is_tenant_role:
                best = request.POST.get('best_time', 'any')
                prof.best_time = (
                    best if best in ('morning', 'afternoon', 'any')
                    else 'any'
                )
                prof.access_note = (
                    request.POST.get('access_note', '').strip()[:500]
                )

            prof.email_updates = 'email_updates' in request.POST
            prof.app_alerts = 'app_alerts' in request.POST
            prof.save()
            saved = True

    return render(request, 'profile.html', {
        'prof': prof,
        'saved': saved,
        'error': error,
        'is_tenant_role': is_tenant_role,
    })


@login_required
def case_list(request):
    if not user_in_groups(request.user, ['Housing Officer', 'Manager']):
        raise PermissionDenied
    cases = list(Case.objects.select_related('report', 'contractor', 'rule_set').order_by('deadline_at', 'deadline'))
    compliance.annotate_cases(cases)
    return render(request, 'case_list.html', {'cases': cases, 'today': date.today()})


@login_required
def case_assign(request, case_id):
    if not user_in_groups(request.user, ['Housing Officer', 'Manager']):
        raise PermissionDenied
    case = get_object_or_404(Case.objects.select_related('report', 'contractor', 'rule_set'), id=case_id)
    # Completed cases cannot be reassigned (workflow.py has the rules).
    can_assign = 'assigned' in workflow.allowed_next_statuses(case, request.user)
    status_code = 200
    if request.method == 'POST':
        form = AssignForm(request.POST)
        if form.is_valid():
            try:
                workflow.change_status(case, 'assigned', request.user,
                                       contractor=form.cleaned_data['contractor'])
            except workflow.TransitionError as error:
                form.add_error(None, str(error))
            else:
                # The tenant and contractor are notified by signals.py when
                # workflow.change_status() writes the "Assigned to" audit row.
                return redirect('case_list')
        status_code = 400
    else:
        form = AssignForm()
    compliance.annotate_cases([case])
    return render(request, 'case_assign.html', {
        'case': case, 'form': form, 'can_assign': can_assign, 'today': date.today(),
    }, status=status_code)


@login_required
def my_cases(request):
    if not user_in_groups(request.user, ['Contractor']):
        raise PermissionDenied
    cases = Case.objects.filter(contractor=request.user).select_related('report').order_by('deadline_at', 'deadline')
    return render(request, 'my_cases.html', {'cases': cases})


@login_required
def case_update(request, case_id):
    if not user_in_groups(request.user, ['Contractor']):
        raise PermissionDenied
    # A contractor can only open their own cases; any other case gives a 404
    case = get_object_or_404(Case.objects.select_related('report'), id=case_id, contractor=request.user)
    # Only the next valid step is offered: Assigned -> In Progress -> Completed.
    allowed = workflow.allowed_next_statuses(case, request.user)
    status_code = 200
    if request.method == 'POST':
        form = StatusForm(request.POST, allowed=allowed)
        if form.is_valid():
            try:
                workflow.change_status(case, form.cleaned_data['status'], request.user)
            except workflow.TransitionError as error:
                form.add_error('status', str(error))
            else:
                return redirect('my_cases')
        status_code = 400
    else:
        form = StatusForm(allowed=allowed)
    return render(request, 'case_update.html', {
        'case': case, 'form': form, 'allowed': allowed,
    }, status=status_code)


@login_required
def dashboard(request):
    if not user_in_groups(request.user, ['Manager']):
        raise PermissionDenied
    form, cases = _filtered_cases(request)
    stats = compliance.dashboard_stats(cases)
    problem_cases = [c for c in cases if c.compliance in ('overdue', 'at_risk')]
    return render(request, 'dashboard.html', {
        'form': form,
        'stats': stats,
        'problem_cases': problem_cases,
        'active_rule_set': compliance.get_active_rule_set(),
        'query': request.GET.urlencode(),
    })


@login_required
def compliance_csv(request):
    """Download the compliance report as CSV (managers only, same filters as the dashboard)."""
    if not user_in_groups(request.user, ['Manager']):
        raise PermissionDenied
    _form, cases = _filtered_cases(request)
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = (
        f'attachment; filename="compliance-report-{date.today():%Y-%m-%d}.csv"'
    )
    response.write('\ufeff')  # byte order mark so Excel opens the file as UTF-8
    writer = csv.writer(response)
    for row in compliance.csv_rows(cases):
        writer.writerow(row)
    return response


def _filtered_cases(request):
    """Cases matching the dashboard filters, each with its compliance state.

    Shared by the dashboard and the CSV report so both always agree.
    Invalid filters (e.g. "from" after "to") are ignored and shown as errors.
    """
    form = DashboardFilterForm(request.GET or None)
    filters = form.cleaned_data if form.is_valid() else {}
    queryset = compliance.filter_cases(
        Case.objects.select_related('report', 'contractor', 'rule_set'), filters
    ).order_by('deadline_at', 'deadline', 'id')
    cases = list(queryset)
    compliance.annotate_cases(cases)
    return form, cases


@login_required
def compliance_rules(request):
    """Manager page: see the England/Scotland rule sets and choose the active one."""
    if not user_in_groups(request.user, ['Manager']):
        raise PermissionDenied
    rules = Prefetch('deadline_rules', queryset=DeadlineRule.objects.order_by('id'))
    rule_sets = list(RuleSet.objects.prefetch_related(rules).order_by('name'))
    return render(request, 'compliance_rules.html', {
        'rule_sets': rule_sets,
        'has_active': any(rs.is_active for rs in rule_sets),
        'fallback': compliance.FALLBACK_WORKING_DAYS,
        'calendars': compliance.calendar_summary(),
    })


@login_required
@require_POST
def activate_rule_set(request, rule_set_id):
    """Switch between England and Scotland rules without changing any code."""
    if not user_in_groups(request.user, ['Manager']):
        raise PermissionDenied
    rule_set = get_object_or_404(RuleSet, id=rule_set_id)
    compliance.activate_rule_set(rule_set)
    messages.success(
        request,
        f'"{rule_set.name}" is now active. New reports use these deadlines; '
        'existing cases keep the deadlines they already have.',
    )
    return redirect('compliance_rules')


def terms(request):
    return render(request, 'terms.html')


NOTIFICATIONS_PER_PAGE = 20


@login_required
def notifications(request):
    """Notification history for the signed-in user only, newest first.

    Viewing this page does not change anything (a GET request should never
    change data). Notifications are marked read with the POST buttons below.
    """
    show = 'unread' if request.GET.get('show') == 'unread' else 'all'
    queryset = Notification.objects.filter(user=request.user).select_related('case', 'case__report')
    if show == 'unread':
        queryset = queryset.filter(is_read=False)
    page = Paginator(queryset, NOTIFICATIONS_PER_PAGE).get_page(request.GET.get('page'))
    for item in page:
        item.was_new = not item.is_read
        item.link = notification_link(item, request.user)
    return render(request, 'notifications.html', {
        'items': page,
        'page': page,
        'show': show,
        'unread_total': Notification.objects.filter(user=request.user, is_read=False).count(),
    })


def _own_notification(request, notification_id):
    """Only the owner can find a notification: anyone else gets 404, so the
    id of another user's notification reveals nothing."""
    return get_object_or_404(
        Notification.objects.select_related('case', 'case__report'),
        pk=notification_id, user=request.user,
    )


def _back_to_notifications(request):
    """Return to the same page and filter the user was on (values checked)."""
    url = reverse('notifications')
    params = {}
    if request.POST.get('show') == 'unread':
        params['show'] = 'unread'
    page = request.POST.get('page', '')
    if page.isdigit() and int(page) > 1:
        params['page'] = page
    return url + ('?' + urlencode(params) if params else '')


@login_required
@require_POST
def notification_read(request, notification_id):
    """Mark one of the user's own notifications as read."""
    note = _own_notification(request, notification_id)
    if not note.is_read:
        note.is_read = True
        note.save(update_fields=['is_read'])
    return redirect(_back_to_notifications(request))


@login_required
@require_POST
def notification_open(request, notification_id):
    """Mark a notification read and go to its repair case.

    The destination page still does its own permission check.
    """
    note = _own_notification(request, notification_id)
    if not note.is_read:
        note.is_read = True
        note.save(update_fields=['is_read'])
    return redirect(notification_link(note, request.user))


@login_required
@require_POST
def notifications_read_all(request):
    """Mark every unread notification of this user (and nobody else) as read."""
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return redirect(_back_to_notifications(request))

@login_required
def report_photo(request, report_id):
    """Serve an uploaded image only to users authorised for its repair case."""
    report = get_object_or_404(
        Report.objects.select_related('tenant'),
        pk=report_id,
    )
    if not report.photo:
        from django.http import Http404
        raise Http404('No photograph is attached to this report.')
    case = Case.objects.filter(report_id=report.pk).only('contractor_id').first()
    allowed = (
        report.tenant_id == request.user.id
        or (case is not None and case.contractor_id == request.user.id)
        or user_in_groups(request.user, ['Housing Officer', 'Manager'])
        or request.user.is_staff
    )
    if not allowed:
        raise PermissionDenied
    try:
        report.photo.open('rb')
    except (FileNotFoundError, OSError):
        from django.http import Http404
        raise Http404('The photograph could not be found.')
    content_type = mimetypes.guess_type(report.photo.name)[0] or 'application/octet-stream'
    filename = get_valid_filename(report.photo.name.split("/")[-1])
    # Only the image types the upload form accepts are shown in the browser.
    # Anything else (e.g. a file added by hand to the media folder) is only
    # offered as a download, so it can never run as a web page.
    disposition = 'inline' if content_type in ('image/jpeg', 'image/png', 'image/webp') else 'attachment'
    response = FileResponse(report.photo, content_type=content_type)
    response['Content-Disposition'] = f'{disposition}; filename="{filename}"'
    response['X-Content-Type-Options'] = 'nosniff'
    response['Content-Security-Policy'] = "default-src 'none'; sandbox"
    response['Cache-Control'] = 'private, no-store'
    return response


def permission_denied(request, exception=None):
    return render(request, '403.html', status=403)


def page_not_found(request, exception=None):
    return render(request, '404.html', status=404)
