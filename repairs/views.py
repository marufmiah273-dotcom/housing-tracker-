from datetime import date, timedelta

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, render, redirect

from .forms import AssignForm, ReportForm, StatusForm
from .models import Case, AuditLog, Notification, RuleSet
from .notifications import notify_assigned, notify_report_submitted
from .utils import add_working_days

# Fallback: kono active rule set na thakle ei number gulo use hobe
DEADLINE_DAYS = {
    'emergency': 1,
    'significant': 5,
    'routine': 10,
}

# Deadline eto working day er moddhe hole "at risk"
AT_RISK_DAYS = 2

STATUS_STEPS = ['reported', 'assigned', 'in_progress', 'completed']


def get_deadline_days(severity):
    rule_set = RuleSet.objects.filter(is_active=True).first()
    if rule_set:
        rule = rule_set.deadline_rules.filter(severity=severity).first()
        if rule:
            return rule.working_days
    return DEADLINE_DAYS[severity]


def user_in_groups(user, names):
    return user.groups.filter(name__in=names).exists()


def get_alert(case, today, risk_date):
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

            days = get_deadline_days(report.severity)
            case = Case.objects.create(
                report=report,
                deadline=add_working_days(date.today(), days),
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
    today = date.today()
    risk_date = add_working_days(today, AT_RISK_DAYS)
    cases = list(Case.objects.select_related('report', 'contractor').order_by('deadline'))
    for case in cases:
        case.alert = get_alert(case, today, risk_date)
    return render(request, 'case_list.html', {'cases': cases})


@login_required
def case_assign(request, case_id):
    if not user_in_groups(request.user, ['Housing Officer', 'Manager']):
        raise PermissionDenied
    case = get_object_or_404(Case, id=case_id)
    if request.method == 'POST':
        form = AssignForm(request.POST)
        if form.is_valid():
            contractor = form.cleaned_data['contractor']
            case.contractor = contractor
            case.status = 'assigned'
            case.save()
            AuditLog.objects.create(
                case=case,
                user=request.user,
                action=f'Assigned to {contractor.username}',
            )
            notify_assigned(case)
            return redirect('case_list')
    else:
        form = AssignForm()
    return render(request, 'case_assign.html', {'case': case, 'form': form})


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
    case = get_object_or_404(Case, id=case_id, contractor=request.user)
    if request.method == 'POST':
        form = StatusForm(request.POST)
        if form.is_valid():
            case.status = form.cleaned_data['status']
            case.save()
            AuditLog.objects.create(
                case=case,
                user=request.user,
                action=f'Status changed to {case.status}',
            )
            return redirect('my_cases')
    else:
        form = StatusForm()
    return render(request, 'case_update.html', {'case': case, 'form': form})


@login_required
def dashboard(request):
    if not user_in_groups(request.user, ['Manager']):
        raise PermissionDenied
    today = date.today()
    risk_date = add_working_days(today, AT_RISK_DAYS)
    cases = list(Case.objects.select_related('report', 'contractor').order_by('deadline'))
    for case in cases:
        case.alert = get_alert(case, today, risk_date)

    stats = {
        'total': len(cases),
        'completed': sum(1 for c in cases if c.status == 'completed'),
        'overdue': sum(1 for c in cases if c.alert == 'OVERDUE'),
        'at_risk': sum(1 for c in cases if c.alert == 'AT RISK'),
        'by_status': {
            label: sum(1 for c in cases if c.status == key)
            for key, label in Case.STATUS_CHOICES
        },
    }
    problem_cases = [c for c in cases if c.alert]
    return render(request, 'dashboard.html', {'stats': stats, 'problem_cases': problem_cases})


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