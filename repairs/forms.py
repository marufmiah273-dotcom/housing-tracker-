from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile, UploadedFile

from .compliance import NO_REGION
from .image_safety import UnsafeImage, clean_image
from .models import REGION_CHOICES, Report, Case


class ReportForm(forms.ModelForm):
    photo = forms.ImageField(
        required=False, validators=[FileExtensionValidator(['jpg', 'jpeg', 'png', 'webp'])],
        help_text='Optional JPG, PNG or WebP image (maximum 5 MB).',
    )

    class Meta:
        model = Report
        fields = ['description', 'severity', 'photo']

    def clean_description(self):
        value = self.cleaned_data['description'].strip()
        if not value:
            raise ValidationError('Please describe the repair problem.')
        if len(value) > 5000:
            raise ValidationError('Description must be 5,000 characters or fewer.')
        return value

    def clean_photo(self):
        """Check the real image content and store a cleaned copy.

        See image_safety.py: the extension and browser content type are not
        trusted, metadata (such as GPS location) is removed, and the file is
        given a random name.
        """
        photo = self.cleaned_data.get('photo')
        if not photo or not isinstance(photo, UploadedFile):
            return photo    # no new upload (e.g. an existing saved photo)
        try:
            data, new_name, content_type = clean_image(photo, size=photo.size)
        except UnsafeImage as exc:
            raise ValidationError(str(exc)) from exc
        return SimpleUploadedFile(new_name, data, content_type=content_type)


class AssignForm(forms.Form):
    # Only active accounts in the Contractor group can be chosen. The server
    # checks this list, so a contractor id typed into the request by hand
    # (e.g. a tenant's id, or a disabled account) is rejected.
    contractor = forms.ModelChoiceField(
        queryset=User.objects.filter(groups__name='Contractor', is_active=True).distinct().order_by('username')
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
