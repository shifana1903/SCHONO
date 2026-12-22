from .models import StudentProfile


def get_or_create_profile_for_user(user):
    profile, _ = StudentProfile.objects.get_or_create(
        user=user,
        defaults={
            "full_name": (user.get_full_name() or user.username).strip(),
            "email": (user.email or user.username).strip().lower(),
        },
    )
    # Keep basic identity in sync if empty.
    changed = False
    if not profile.email:
        profile.email = (user.email or user.username).strip().lower()
        changed = True
    if not profile.full_name:
        profile.full_name = (user.get_full_name() or user.username).strip()
        changed = True
    if changed:
        profile.save(update_fields=["email", "full_name", "updated_at"])
    return profile


def profile_completion_percent(profile):
    return profile.profile_completion_percent if profile else 0
