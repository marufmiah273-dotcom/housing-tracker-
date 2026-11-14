from django.conf import settings
from django.contrib.auth.models import User
from django.db import models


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
    deadline = models.DateField(null=True, blank=True)
    contractor = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='assigned_cases'
    )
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
    name = models.CharField(max_length=100, unique=True)
    is_active = models.BooleanField(default=False)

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
    working_days = models.PositiveIntegerField()

    class Meta:
        unique_together = ('rule_set', 'severity')

    def __str__(self):
        return f"{self.rule_set.name}: {self.severity} = {self.working_days} days"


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