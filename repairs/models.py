from django.conf import settings
from django.contrib.auth.models import User
from django.db import models

from . import deadlines

# Holiday calendars, named as on https://www.gov.uk/bank-holidays.json
ENGLAND_AND_WALES = 'england-and-wales'
SCOTLAND = 'scotland'
REGION_CHOICES = [
    (ENGLAND_AND_WALES, 'England and Wales'),
    (SCOTLAND, 'Scotland'),
]


class Report(models.Model):
    SEVERITY_CHOICES = [
        ('emergency', 'Emergency'),
        ('significant', 'Significant'),
        ('routine', 'Routine'),
    ]

    tenant = models.ForeignKey(User, on_delete=models.CASCADE)
    description = models.TextField()
    photo = models.ImageField(upload_to='reports/', blank=True, null=True)
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Report #{self.id} - {self.severity}"


class Case(models.Model):
    STATUS_CHOICES = [
        ('reported', 'Reported'),
        ('assigned', 'Assigned'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
    ]

    report = models.OneToOneField(Report, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='reported')
    # `deadline` is the due DATE (used by the existing pages and PDF).
    # `deadline_at` is the exact due date AND time, needed for hourly rules.
    deadline = models.DateField(null=True, blank=True)
    deadline_at = models.DateTimeField(null=True, blank=True)
    # A copy of the rule used, so later rule changes never alter old cases.
    deadline_unit = models.CharField(max_length=20, choices=deadlines.UNIT_CHOICES, blank=True)
    deadline_period = models.PositiveIntegerField(null=True, blank=True)
    rule_label = models.CharField(max_length=200, blank=True)
    # Which bank holiday calendar was used (blank = weekends only).
    rule_region = models.CharField(max_length=30, choices=REGION_CHOICES, blank=True)
    # The rule set that was active when the deadline was calculated.
    rule_set = models.ForeignKey(
        'RuleSet', on_delete=models.SET_NULL, null=True, blank=True, related_name='cases'
    )
    contractor = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='assigned_cases'
    )
    # When the contractor marked the repair completed (see workflow.py).
    completed_at = models.DateTimeField(null=True, blank=True)
    rating = models.PositiveSmallIntegerField(null=True, blank=True)
    feedback = models.TextField(blank=True)

    def __str__(self):
        return f"Case for report #{self.report.id} ({self.status})"


class AuditLog(models.Model):
    case = models.ForeignKey(Case, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=200)
    timestamp = models.DateTimeField(auto_now_add=True)


class RuleSet(models.Model):
    """A set of deadline rules, e.g. England or Scotland.

    Exactly one rule set is active. Switching the active rule set (in admin or
    on the Compliance rules page) changes the deadlines of NEW reports only.
    """
    name = models.CharField(max_length=100, unique=True)
    is_active = models.BooleanField(default=False)
    region = models.CharField(
        max_length=30, choices=REGION_CHOICES, default=ENGLAND_AND_WALES,
        help_text='Which bank holiday calendar is used for working days.',
    )
    description = models.TextField(blank=True)
    at_risk_working_days = models.PositiveSmallIntegerField(
        default=2, help_text='Working-day deadlines this close are shown as at risk.'
    )
    at_risk_hours = models.PositiveSmallIntegerField(
        default=6, help_text='Hourly deadlines this close are shown as at risk.'
    )

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Ekshathe shudhu ekta rule set active thakbe
        if self.is_active:
            RuleSet.objects.exclude(pk=self.pk).update(is_active=False)

    def __str__(self):
        return self.name + (' (active)' if self.is_active else '')


class DeadlineRule(models.Model):
    rule_set = models.ForeignKey(
        RuleSet, on_delete=models.CASCADE, related_name='deadline_rules'
    )
    severity = models.CharField(max_length=20, choices=Report.SEVERITY_CHOICES)
    # `period` was called `working_days` before deadlines could also be in hours.
    unit = models.CharField(max_length=20, choices=deadlines.UNIT_CHOICES, default=deadlines.WORKING_DAYS)
    period = models.PositiveIntegerField()
    milestone = models.CharField(
        max_length=200, blank=True, help_text='What must be done by the deadline.'
    )
    legal_source = models.URLField(blank=True, help_text='Official source for this rule.')
    is_demonstration = models.BooleanField(
        default=False, help_text='Tick if this rule is NOT a legal requirement.'
    )
    notes = models.TextField(blank=True)

    class Meta:
        unique_together = ('rule_set', 'severity')

    def describe(self):
        return deadlines.describe_rule(self.unit, self.period)

    def __str__(self):
        return f"{self.rule_set.name}: {self.severity} = {self.describe()}"


class BankHoliday(models.Model):
    """A day that is not a working day in one part of the UK.

    Filled from https://www.gov.uk/bank-holidays.json (see migration 0005 and
    the import_bank_holidays command). Managers can add extra days in admin.
    """
    date = models.DateField()
    region = models.CharField(max_length=30, choices=REGION_CHOICES)
    name = models.CharField(max_length=100)

    class Meta:
        ordering = ['date']
        constraints = [
            models.UniqueConstraint(fields=['date', 'region'], name='unique_holiday_per_region'),
        ]

    def __str__(self):
        return f'{self.date} {self.name} ({self.get_region_display()})'


class DeadlineHistory(models.Model):
    """Every deadline a case has had. Rows are only ever added, never edited,
    so earlier deadlines are preserved when a deadline is recalculated."""
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='deadline_history')
    deadline_at = models.DateTimeField()
    rule_label = models.CharField(max_length=200, blank=True)
    reason = models.CharField(max_length=200)
    changed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
        verbose_name_plural = 'deadline history'

    def __str__(self):
        return f'Case #{self.case_id}: {self.deadline_at:%d %b %Y %H:%M} ({self.reason})'


class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    case = models.ForeignKey('Case', null=True, blank=True, on_delete=models.CASCADE)
    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user}: {self.message}'


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    phone = models.CharField(max_length=30, blank=True)
    best_time = models.CharField(max_length=20, default='any')
    access_note = models.TextField(blank=True)
    email_updates = models.BooleanField(default=True)
    app_alerts = models.BooleanField(default=True)

    def __str__(self):
        return f'Profile of {self.user}'