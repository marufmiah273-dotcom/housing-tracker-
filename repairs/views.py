from datetime import date

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, render, redirect

from .forms import AssignForm, ReportForm, StatusForm
from .models import Case, AuditLog, RuleSet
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


@login_required
def home(request):
    groups = request.user.groups.values_list('name', flat=True)
    return render(request, 'home.html', {
        'groups': groups,
        'is_staff_role': user_in_groups(request.user, ['Housing Officer', 'Manager']),
        'is_contractor': user_in_groups(request.user, ['Contractor']),
        'is_manager': user_in_groups(request.user, ['Manager']),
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