from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from .models import StudentProfile
from .services import normalize_email


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def sync_profile_email_from_user(sender, instance, **kwargs):
    """Keep StudentProfile.email aligned with the authoritative Django User.email.

    An empty User.email never overwrites a valid profile email, and no UPDATE is
    issued when the values already match.
    """
    if kwargs.get("raw"):
        return
    user_email = normalize_email(instance.email)
    if not user_email:
        return
    StudentProfile.objects.filter(user_id=instance.pk).exclude(email=user_email).update(
        email=user_email,
        updated_at=timezone.now(),
    )


@receiver(post_save, sender=StudentProfile)
def sync_profile_email_on_profile_save(sender, instance, **kwargs):
    """Prevent a profile save from diverging from a non-empty User.email."""
    if kwargs.get("raw"):
        return
    user_email = normalize_email(instance.user.email)
    if not user_email or normalize_email(instance.email) == user_email:
        return
    instance.email = user_email
    StudentProfile.objects.filter(pk=instance.pk).update(
        email=user_email,
        updated_at=timezone.now(),
    )
