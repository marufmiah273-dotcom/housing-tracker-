from django import forms
from django.contrib.auth.models import User

from .models import Report, Case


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