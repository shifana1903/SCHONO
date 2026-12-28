from django import forms

from .models import Scholarship


class ScholarshipFilterForm(forms.Form):
    q = forms.CharField(max_length=150, required=False)
    category = forms.CharField(max_length=120, required=False)
    education_level = forms.ChoiceField(
        choices=[("", "All Levels"), *Scholarship.EducationLevel.choices],
        required=False,
    )
    state = forms.CharField(max_length=100, required=False)
    max_amount = forms.DecimalField(max_digits=12, decimal_places=2, min_value=0, required=False)
    deadline = forms.ChoiceField(
        choices=[("", "Any Deadline"), ("upcoming", "Upcoming / Open"), ("30", "Within 30 days"), ("closed", "Closed")],
        required=False,
    )
