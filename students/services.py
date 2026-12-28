from functools import wraps

from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.db import IntegrityError, transaction
from django.http import HttpResponseForbidden
from django.shortcuts import redirect
from django.urls import reverse

from .models import StudentProfile


def normalize_email(value):
    """Canonical email normalization shared by registration and profile sync."""
    return (value or "").strip().lower()


def get_profile_for_user(user):
    """Retrieve an existing StudentProfile for an ordinary student, or None.

    Never creates a profile as a side effect of viewing a page, and never treats
    staff/superusers as students.
    """
    if not user or not user.is_authenticated or user.is_staff or user.is_superuser:
        return None
    return StudentProfile.objects.filter(user=user).first()


def get_or_create_profile_for_user(user):
    """Backward-compatible alias for get_profile_for_user (retrieval only)."""
    return get_profile_for_user(user)


def create_student_profile_for_user(user, *, full_name=None, email=None, phone_number=""):
    """Explicitly create a StudentProfile for a regular student.

    Returns (profile, created). Concurrent creation attempts are handled safely
    by catching the OneToOne uniqueness IntegrityError and returning the existing row.
    """
    if not user or not user.is_authenticated or user.is_staff or user.is_superuser:
        raise ValueError("Student profiles can only be created for regular students.")
    try:
        with transaction.atomic():
            profile = StudentProfile.objects.create(
                user=user,
                full_name=(full_name or user.get_full_name() or user.username).strip(),
                email=normalize_email(email or user.email or user.username),
                phone_number=(phone_number or "").strip(),
            )
    except IntegrityError:
        existing = StudentProfile.objects.filter(user=user).first()
        if existing is not None:
            return existing, False
        raise
    return profile, True


def student_only(view_func):
    """Require an authenticated non-staff student with an existing profile.

    Anonymous users are redirected to login, staff/superusers receive 403, and
    students without a profile are redirected to the explicit completion workflow.
    """
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path(), reverse("login"))
        if request.user.is_staff or request.user.is_superuser:
            return HttpResponseForbidden("This student workflow is available to students only.")
        if get_profile_for_user(request.user) is None:
            messages.error(request, "Please complete your student profile before continuing.")
            return redirect("student_details")
        return view_func(request, *args, **kwargs)
    return _wrapped


def profile_completion_percent(profile):
    return profile.profile_completion_percent if profile else 0
