"""Create student notifications when tracked statuses meaningfully change."""

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from applications.models import Application
from documents.models import Document

from .services import notify_application_status_change, notify_document_verification


@receiver(pre_save, sender=Document)
def capture_document_previous_status(sender, instance, **kwargs):
    if instance.pk is None:
        instance._previous_verification_status = None
        return
    instance._previous_verification_status = (
        Document.objects.filter(pk=instance.pk)
        .values_list("verification_status", flat=True)
        .first()
    )


@receiver(post_save, sender=Document)
def create_document_verification_notification(sender, instance, created, raw, **kwargs):
    if raw:
        return
    previous = getattr(instance, "_previous_verification_status", None)
    if created and instance.verification_status == Document.VerificationStatus.PENDING:
        return
    notify_document_verification(instance, previous_status=previous)


@receiver(pre_save, sender=Application)
def capture_application_previous_status(sender, instance, **kwargs):
    if instance.pk is None:
        instance._previous_application_status = None
        return
    instance._previous_application_status = (
        Application.objects.filter(pk=instance.pk)
        .values_list("application_status", flat=True)
        .first()
    )


@receiver(post_save, sender=Application)
def create_application_status_notification(sender, instance, created, raw, **kwargs):
    if raw:
        return
    notify_application_status_change(
        instance,
        previous_status=getattr(instance, "_previous_application_status", None),
    )
