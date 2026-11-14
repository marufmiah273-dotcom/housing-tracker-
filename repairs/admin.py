import csv
from datetime import date, timedelta

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from django.http import HttpResponse
from django.utils.html import format_html, format_html_join

from .models import AuditLog, Case, DeadlineRule, Report, RuleSet


class AuditLogInline(admin.TabularInline):
    """Shows the history of a case on the case page. Read only."""
    model = AuditLog
    extra = 0
    can_delete = False
    fields = ('timestamp', 'user', 'action')
    readonly_fields = ('timestamp', 'user', 'action')
    ordering = ('-timestamp',)
    verbose_name_plural = 'History (audit log)'

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Case)
class CaseAdmin(admin.ModelAdmin):
    list_display = ('case_no', 'problem', 'urgency', 'status_pill', 'contractor', 'deadline', 'alert')
    list_filter = ('status', 'report__severity', 'contractor')
    search_fields = ('report__description', 'contractor__username')
    ordering = ('deadline',)
    list_select_related = ('report', 'contractor')
    list_per_page = 20
    inlines = [AuditLogInline]
    actions = ['mark_completed', 'export_csv']

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if change and form.changed_data:
            text = 'Edited in admin: ' + ', '.join(form.changed_data)
        elif not change:
            text = 'Created in admin'
        else:
            return
        AuditLog.objects.create(case=obj, user=request.user, action=text[:200])

    @admin.action(description='Mark selected cases as completed')
    def mark_completed(self, request, queryset):
        count = 0
        for case in queryset.exclude(status='completed'):
            case.status = 'completed'
            case.save()
            AuditLog.objects.create(
                case=case,
                user=request.user,
                action='Status changed to completed (admin)',
            )
            count += 1
        self.message_user(request, f'{count} case(s) marked as completed.')

    @admin.action(description='Export selected cases to CSV')
    def export_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="cases.csv"'
        writer = csv.writer(response)
        writer.writerow(['Case', 'Description', 'Urgency', 'Status', 'Contractor', 'Deadline'])
        for case in queryset.select_related('report', 'contractor'):
            writer.writerow([
                case.id,
                case.report.description,
                case.report.severity,
                case.get_status_display(),
                case.contractor.username if case.contractor else '',
                case.deadline,
            ])
        return response

    @admin.display(description='Case', ordering='id')
    def case_no(self, obj):
        return f'#{obj.id}'

    @admin.display(description='Problem')
    def problem(self, obj):
        return obj.report.description[:60]

    @admin.display(description='Urgency', ordering='report__severity')
    def urgency(self, obj):
        sev = obj.report.severity
        return format_html('<span class="sev {}">{}</span>', sev, sev.capitalize())

    @admin.display(description='Status', ordering='status')
    def status_pill(self, obj):
        return format_html('<span class="pill {}">{}</span>', obj.status, obj.get_status_display())

    @admin.display(description='Alert')
    def alert(self, obj):
        if obj.status != 'completed' and obj.deadline < date.today():
            return format_html('<span class="flag overdue">{}</span>', 'Overdue')
        return ''


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ('report_no', 'tenant', 'urgency', 'short', 'photo_thumb', 'created_at')
    list_filter = ('severity',)
    search_fields = ('description', 'tenant__username')
    date_hierarchy = 'created_at'
    ordering = ('-created_at',)
    list_select_related = ('tenant',)

    @admin.display(description='Report', ordering='id')
    def report_no(self, obj):
        return f'#{obj.id}'

    @admin.display(description='Urgency', ordering='severity')
    def urgency(self, obj):
        return format_html('<span class="sev {}">{}</span>', obj.severity, obj.severity.capitalize())

    @admin.display(description='Description')
    def short(self, obj):
        return obj.description[:70]

    @admin.display(description='Photo')
    def photo_thumb(self, obj):
        if obj.photo:
            return format_html('<img class="thumb" src="{}" alt="">', obj.photo.url)
        return '-'


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    # The audit log is read only: nobody can add, edit or delete entries.
    list_display = ('when', 'case_no', 'who', 'what')
    list_filter = ('user',)
    search_fields = ('action', 'user__username')
    date_hierarchy = 'timestamp'
    ordering = ('-timestamp',)
    list_select_related = ('case', 'user')
    list_per_page = 25

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description='When', ordering='timestamp')
    def when(self, obj):
        return obj.timestamp.strftime('%d %b %Y, %H:%M')

    @admin.display(description='Case', ordering='case')
    def case_no(self, obj):
        return f'#{obj.case_id}'

    @admin.display(description='Who', ordering='user__username')
    def who(self, obj):
        return obj.user.username if obj.user else 'Deleted user'

    @admin.display(description='Action', ordering='action')
    def what(self, obj):
        return format_html('<span class="act">{}</span>', obj.action)


class DeadlineRuleInline(admin.TabularInline):
    model = DeadlineRule
    extra = 3


@admin.register(RuleSet)
class RuleSetAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active', 'rules')
    inlines = [DeadlineRuleInline]

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('deadline_rules')

    @admin.display(description='Deadlines (working days)')
    def rules(self, obj):
        return ', '.join(f'{r.severity}: {r.working_days}' for r in obj.deadline_rules.all()) or '-'


admin.site.unregister(User)


@admin.register(User)
class RepairUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'roles', 'is_staff', 'is_active', 'last_login')
    list_filter = ('groups', 'is_staff', 'is_active')

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('groups')

    @admin.display(description='Roles')
    def roles(self, obj):
        names = [(g.name,) for g in obj.groups.all()]
        if not names:
            return '-'
        return format_html_join('', '<span class="role">{}</span>', names)


# Admin home page: statistics, charts, overdue cases and recent audit log
STATUS_COLORS = {
    'reported': '#5b6770',
    'assigned': '#2b5fa8',
    'in_progress': '#6b4fa0',
    'completed': '#2e7d4f',
}


def _repair_stats():
    today = date.today()
    cases = Case.objects.all()
    open_cases = cases.exclude(status='completed')
    overdue_qs = open_cases.filter(deadline__lt=today)
    total = cases.count()
    overdue = overdue_qs.count()

    # Donut chart: share of cases per status
    parts, legend, start = [], [], 0.0
    for key, label in Case.STATUS_CHOICES:
        count = cases.filter(status=key).count()
        share = (count * 100.0 / total) if total else 0.0
        color = STATUS_COLORS.get(key, '#5b6770')
        if count:
            parts.append(f'{color} {start:.2f}% {start + share:.2f}%')
        legend.append({'label': label, 'count': count, 'color': color})
        start += share
    donut = 'conic-gradient(' + ', '.join(parts) + ')' if parts else 'conic-gradient(#d3dad9 0 100%)'

    # Bar chart: new reports per day, last 14 days
    days = [today - timedelta(days=i) for i in range(13, -1, -1)]
    per_day = {d: 0 for d in days}
    for created in Report.objects.filter(created_at__date__gte=days[0]).values_list('created_at', flat=True):
        if created.date() in per_day:
            per_day[created.date()] += 1
    biggest = max(per_day.values()) or 1
    daily = [
        {'label': d.strftime('%d %b'), 'count': per_day[d], 'pct': max(per_day[d] * 100 // biggest, 4)}
        for d in days
    ]

    # Cases that need attention now
    overdue_cases = list(overdue_qs.select_related('report', 'contractor').order_by('deadline')[:6])
    for case in overdue_cases:
        case.days_late = (today - case.deadline).days

    return {
        'total': total,
        'open': open_cases.count(),
        'overdue': overdue,
        'on_track': round(100 * (total - overdue) / total) if total else 100,
        'completed': cases.filter(status='completed').count(),
        'reports': Report.objects.count(),
        'reports_7d': sum(per_day[d] for d in days[-7:]),
        'users': User.objects.count(),
        'donut': donut,
        'legend': legend,
        'daily': daily,
        'by_urgency': [
            (label, cases.filter(report__severity=key).count())
            for key, label in Report.SEVERITY_CHOICES
        ],
        'overdue_cases': overdue_cases,
    }


_original_index = admin.site.index


def dashboard_index(request, extra_context=None):
    extra_context = extra_context or {}
    extra_context['repair_stats'] = _repair_stats()
    extra_context['recent_logs'] = AuditLog.objects.select_related('user').order_by('-timestamp')[:6]
    return _original_index(request, extra_context)


admin.site.index = dashboard_index
admin.site.index_template = 'admin/repair_index.html'