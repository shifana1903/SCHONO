from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.db.models import Q

from students.models import StudentProfile
from students.services import normalize_email


class DuplicateStudentEmailError(Exception):
    """Raised when a concurrent registration loses the unique-email race."""


def email_exists(email):
    """Case-insensitive duplicate check against both username and email fields."""
    normalized = normalize_email(email)
    if not normalized:
        return False
    return User.objects.filter(
        Q(username__iexact=normalized) | Q(email__iexact=normalized)
    ).exists()


def create_student_account(*, email, full_name, mobile, password):
    """Atomically create a User and its single StudentProfile.

    Registration keeps username = normalized email (existing username strategy).
    Raises DuplicateStudentEmailError if a concurrent request wins the uniqueness race.
    """
    normalized_email = normalize_email(email)
    cleaned_name = (full_name or "").strip()
    cleaned_mobile = (mobile or "").strip()
    name_parts = cleaned_name.split(None, 1)

    user = User(
        username=normalized_email,
        email=normalized_email,
        first_name=name_parts[0][:30],
        last_name=(name_parts[1] if len(name_parts) > 1 else "")[:150],
    )
    user.set_password(password)
    try:
        with transaction.atomic():
            user.save()
            StudentProfile.objects.create(
                user=user,
                full_name=cleaned_name,
                email=normalized_email,
                phone_number=cleaned_mobile,
            )
    except IntegrityError as exc:
        raise DuplicateStudentEmailError("An account with this email address already exists.") from exc
    return user
