from django.contrib import admin
from .models import Report, Case, AuditLog, RuleSet, DeadlineRule

admin.site.register(Report)
admin.site.register(Case)
admin.site.register(AuditLog)


class DeadlineRuleInline(admin.TabularInline):
    model = DeadlineRule
    extra = 3


@admin.register(RuleSet)
class RuleSetAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active')
    inlines = [DeadlineRuleInline]