from django import forms
from django.utils import timezone

from .models import StudentProfile
from .services import normalize_email

# Canonical values aligned with Scholarship.EducationLevel (excluding "Any",
# which is a scholarship criterion rather than a student attribute).
SUPPORTED_EDUCATION_LEVELS = (
    "Higher Secondary",
    "Diploma",
    "ITI",
    "Undergraduate",
    "Postgraduate",
)

# Years 1-4 are canonicalized by the eligibility engine; "Final Year" is kept
# verbatim because course duration cannot be inferred from the data model.
SUPPORTED_ACADEMIC_YEARS = (
    "1st Year",
    "2nd Year",
    "3rd Year",
    "4th Year",
    "Final Year",
)

ACADEMIC_YEAR_NUMBERS = {
    "1st Year": 1,
    "2nd Year": 2,
    "3rd Year": 3,
    "4th Year": 4,
}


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
        value = normalize_email(self.cleaned_data.get("email"))
        if not value:
            return value
        user = getattr(self.instance, "user", None)
        authoritative = normalize_email(user.email) if user and user.is_authenticated else ""
        if authoritative and value != authoritative:
            raise forms.ValidationError(
                "Your account email is authoritative; update it through your account settings."
            )
        return value

    def clean_income_category(self):
        value = (self.cleaned_data.get("income_category") or "").strip()
        if not value:
            return ""
        valid_values = {choice[0] for choice in StudentProfile.INCOME_CATEGORY_CHOICES}
        if value not in valid_values:
            raise forms.ValidationError("Select a valid income category.")
        return value

    def clean_date_of_birth(self):
        dob = self.cleaned_data.get("date_of_birth")
        if dob and dob > timezone.localdate():
            raise forms.ValidationError("Date of birth cannot be in the future.")
        return dob

    def clean_education_level(self):
        value = (self.cleaned_data.get("education_level") or "").strip()
        if not value:
            return ""
        canonical = {level.lower(): level for level in SUPPORTED_EDUCATION_LEVELS}.get(value.lower())
        if canonical is None:
            raise forms.ValidationError("Select a valid education level.")
        return canonical

    def clean_current_academic_year(self):
        value = (self.cleaned_data.get("current_academic_year") or "").strip()
        if not value:
            return ""
        canonical = {year.lower(): year for year in SUPPORTED_ACADEMIC_YEARS}.get(value.lower())
        if canonical is None:
            raise forms.ValidationError("Select a valid current academic year.")
        return canonical

    def clean_community_category(self):
        return (self.cleaned_data.get("community_category") or "").strip()

    def clean(self):
        cleaned = super().clean()
        admission_year = cleaned.get("admission_year")
        academic_year = cleaned.get("current_academic_year")
        current_year = timezone.localdate().year
        year_number = ACADEMIC_YEAR_NUMBERS.get(academic_year)

        if admission_year and admission_year > current_year:
            self.add_error("admission_year", "Admission year cannot be in the future.")
        elif admission_year and year_number and admission_year + year_number - 1 > current_year:
            # Nth Year implies admission happened no later than current_year - (N - 1).
            # No course duration is assumed; "Final Year" is not checked.
            self.add_error(
                "current_academic_year",
                "Current academic year is inconsistent with the admission year.",
            )
        return cleaned
