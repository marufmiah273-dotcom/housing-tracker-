from django import forms
from django.contrib.auth.models import User

from .compliance import NO_REGION
from .models import REGION_CHOICES, Report, Case


class ReportForm(forms.ModelForm):
    class Meta:
        model = Report
        fields = ['description', 'severity', 'photo']


class AssignForm(forms.Form):
    contractor = forms.ModelChoiceField(
        queryset=User.objects.filter(groups__name='Contractor')
    )


class StatusForm(forms.Form):
    status = forms.ChoiceField(choices=[
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
    ])

    def __init__(self, *args, allowed=None, **kwargs):
        """`allowed`: the statuses workflow.py permits for this case and user.
        Only those are offered, so an invalid choice fails form validation."""
        super().__init__(*args, **kwargs)
        if allowed is not None:
            self.fields['status'].choices = [
                (key, label) for key, label in self.fields['status'].choices if key in allowed
            ]

class DashboardFilterForm(forms.Form):
    """Filters for the compliance dashboard and the CSV report (sent as GET)."""
    date_from = forms.DateField(
        required=False, label='Reported from', widget=forms.DateInput(attrs={'type': 'date'})
    )
    date_to = forms.DateField(
        required=False, label='Reported to', widget=forms.DateInput(attrs={'type': 'date'})
    )
    status = forms.ChoiceField(required=False, choices=[('', 'All statuses')] + Case.STATUS_CHOICES)
    severity = forms.ChoiceField(
        required=False, choices=[('', 'All severities')] + Report.SEVERITY_CHOICES
    )
    region = forms.ChoiceField(
        required=False,
        choices=[('', 'England and Scotland')] + REGION_CHOICES + [(NO_REGION, 'Fallback rule')],
    )

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get('date_from'), cleaned.get('date_to')
        if start and end and start > end:
            raise forms.ValidationError('"Reported from" must be on or before "Reported to".')
        return cleaned
