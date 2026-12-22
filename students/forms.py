from django import forms

from .models import StudentProfile


class StudentProfileForm(forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = [
            "full_name",
            "date_of_birth",
            "gender",
            "email",
            "phone_number",
            "address",
            "district",
            "state",
            "pin_code",
            "college_name",
            "college_type",
            "education_level",
            "course",
            "department",
            "current_academic_year",
            "admission_year",
            "cgpa",
            "percentage",
            "previous_academic_qualification",
            "annual_family_income",
            "parent_guardian_occupation",
            "income_category",
            "community_category",
            "school_background",
            "other_eligibility_info",
        ]
        widgets = {
            "date_of_birth": forms.DateInput(attrs={"type": "date"}),
            "address": forms.Textarea(attrs={"rows": 2}),
            "other_eligibility_info": forms.Textarea(attrs={"rows": 2}),
        }

    def clean_phone_number(self):
        value = (self.cleaned_data.get("phone_number") or "").strip()
        if value and (not value.isdigit() or len(value) != 10):
            raise forms.ValidationError("Enter a valid 10-digit phone number.")
        return value

    def clean_pin_code(self):
        value = (self.cleaned_data.get("pin_code") or "").strip()
        if value and (not value.isdigit() or len(value) != 6):
            raise forms.ValidationError("Enter a valid 6-digit PIN code.")
        return value

    def clean_email(self):
        return (self.cleaned_data.get("email") or "").strip().lower()

    def clean(self):
        cleaned = super().clean()
        cgpa = cleaned.get("cgpa")
        percentage = cleaned.get("percentage")
        if cgpa is None and percentage is None and cleaned.get("cgpa_percentage") is None:
            # Not blocking save; but dashboard/profile completion will reflect missing score.
            pass
        return cleaned
