from django import forms
from django.utils import timezone

from .models import Application


class ApplicationTrackingForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = (
            "application_status",
            "applied_date",
            "application_reference_number",
            "student_remarks",
        )
        widgets = {
            "application_status": forms.Select(attrs={"class": "form-select"}),
            "applied_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "application_reference_number": forms.TextInput(attrs={"class": "form-control"}),
            "student_remarks": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }

    def clean_applied_date(self):
        applied_date = self.cleaned_data.get("applied_date")
        if applied_date and applied_date > timezone.localdate():
            raise forms.ValidationError("Applied date cannot be in the future.")
        return applied_date
