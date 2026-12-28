import logging

from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordResetForm, UserCreationForm
from django.contrib.auth.models import User
from django.db import transaction

from students.models import StudentProfile

logger = logging.getLogger(__name__)


class StudentRegistrationForm(UserCreationForm):
    full_name = forms.CharField(max_length=150, required=True, label="Full Name")
    email = forms.EmailField(required=True, label="Email Address")
    mobile = forms.CharField(max_length=10, min_length=10, required=True, label="Mobile Number")

    class Meta:
        model = User
        fields = ("full_name", "email", "mobile", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # UserCreationForm adds password1/password2 with help text; keep defaults.

    def clean_full_name(self):
        name = self.cleaned_data["full_name"].strip()
        if len(name) < 2:
            raise forms.ValidationError("Please enter your full name.")
        return name

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(username__iexact=email).exists() or User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email

    def clean_mobile(self):
        mobile = self.cleaned_data["mobile"].strip()
        if not mobile.isdigit() or len(mobile) != 10:
            raise forms.ValidationError("Enter a valid 10-digit mobile number.")
        return mobile

    def save(self, commit=True):
        user = super().save(commit=False)
        email = self.cleaned_data["email"].strip().lower()
        full_name = self.cleaned_data["full_name"].strip()
        mobile = self.cleaned_data["mobile"].strip()
        user.username = email
        user.email = email
        parts = full_name.split(None, 1)
        user.first_name = parts[0][:30]
        user.last_name = (parts[1] if len(parts) > 1 else "")[:150]
        if commit:
            try:
                with transaction.atomic():
                    user.save()
                    StudentProfile.objects.update_or_create(
                        user=user,
                        defaults={"full_name": full_name, "email": email, "phone_number": mobile},
                    )
            except Exception:
                logger.exception("Registration failed during user/profile creation; transaction rolled back.")
                raise
        return user


class EmailAuthenticationForm(AuthenticationForm):
    username = forms.EmailField(
        required=True,
        label="Email Address",
        widget=forms.EmailInput(attrs={"autofocus": True, "class": "form-control", "placeholder": "student@example.edu"}),
    )
    password = forms.CharField(
        required=True,
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Enter your password"}),
    )

    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "Invalid email or password. Please check your credentials and try again.",
    }

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()


class SchonoPasswordResetForm(PasswordResetForm):
    email = forms.EmailField(
        required=True,
        label="Registered Email Address",
        widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "student@example.edu"}),
    )
