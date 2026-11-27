import csv
from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Prefetch
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render, redirect
from django.views.decorators.http import require_POST

from . import compliance, workflow
from .forms import AssignForm, DashboardFilterForm, ReportForm, StatusForm
from .models import Case, AuditLog, DeadlineRule, Notification, RuleSet
from .notifications import notify_assigned, notify_report_submitted

# Fallback: kono active rule set na thakle ei number gulo use hobe
# (the numbers now live in compliance.py; this name is kept for older code)
DEADLINE_DAYS = compliance.FALLBACK_WORKING_DAYS

# Deadline eto working day er moddhe hole "at risk"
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
        latest.left = working_days_left(today, latest.deadline)
        latest.step = STATUS_STEPS.index(latest.status)
    groups = request.user.groups.values_list('name', flat=True)
    return render(request, 'home.html', {
        'groups': groups,
        'is_staff_role': user_in_groups(request.user, ['Housing Officer', 'Manager']),
        'is_contractor': user_in_groups(request.user, ['Contractor']),
        'is_manager': user_in_groups(request.user, ['Manager']),
        'today': today,
        'my_total': len(my_cases),
        'my_active': sum(1 for c in my_cases if c.status != 'completed'),
        'my_done': sum(1 for c in my_cases if c.status == 'completed'),
        'latest': latest,
        'last_note': Notification.objects.filter(user=request.user).first(),
    })


@login_required
def report_create(request):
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
            notify_report_submitted(case)
            return redirect('report_done')
    else:
        form = ReportForm()
    return render(request, 'report_form.html', {'form': form})


@login_required
def report_done(request):
    return render(request, 'report_done.html')


@login_required
def my_reports(request):
    """A tenant sees their own reports with progress, deadline countdown and history."""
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
    for case in cases:
        case.step = STATUS_STEPS.index(case.status)
        case.left = working_days_left(today, case.deadline)
    return render(request, 'my_reports.html', {'cases': cases, 'today': today})


@login_required
def case_feedback(request, case_id):
    """Tenant rates a completed repair."""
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
    from django.http import HttpResponse

    from .pdf import build_case_pdf

    case = get_object_or_404(
        Case.objects.select_related('report', 'report__tenant', 'contractor'),
        id=case_id,
        report__tenant=request.user,
    )
    logs = list(case.auditlog_set.select_related('user').order_by('timestamp'))
    response = HttpResponse(build_case_pdf(case, logs), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="report-{case.report.id}.pdf"'
    return response


@login_required
def profile(request):
    """Contact details and notification settings."""
    from .models import Profile

    prof, _ = Profile.objects.get_or_create(user=request.user)
    saved = False
    if request.method == 'POST':
        request.user.email = request.POST.get('email', '').strip()[:254]
        request.user.save(update_fields=['email'])
        prof.phone = request.POST.get('phone', '').strip()[:30]
        best = request.POST.get('best_time', 'any')
        prof.best_time = best if best in ('morning', 'afternoon', 'any') else 'any'
        prof.access_note = request.POST.get('access_note', '').strip()[:500]
        prof.email_updates = 'email_updates' in request.POST
        prof.app_alerts = 'app_alerts' in request.POST
        prof.save()
        saved = True
    return render(request, 'profile.html', {'prof': prof, 'saved': saved})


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
                notify_assigned(case)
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
    cases = Case.objects.filter(contractor=request.user).select_related('report').order_by('deadline')
    return render(request, 'my_cases.html', {'cases': cases})


@login_required
def case_update(request, case_id):
    if not user_in_groups(request.user, ['Contractor']):
        raise PermissionDenied
    # Contractor shudhu nijer case pabe, onno der ta e 404 dekhabe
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


@login_required
def notifications(request):
    """Shows the user's notifications, then marks them as read."""
    items = list(Notification.objects.filter(user=request.user).select_related('case')[:50])
    for item in items:
        item.was_new = not item.is_read
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return render(request, 'notifications.html', {'items': items})