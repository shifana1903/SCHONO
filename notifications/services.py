import logging
from datetime import timedelta

from django.db import IntegrityError
from django.utils import timezone

from scholarships.services import get_eligible_scholarships
from students.models import StudentProfile

from .models import Notification

logger = logging.getLogger(__name__)

_REMARK_LIMIT = 200


def _is_regular_student(user):
    return bool(
        user
        and getattr(user, "is_authenticated", False)
        and not getattr(user, "is_staff", False)
        and not getattr(user, "is_superuser", False)
    )


def create_notification(
    *,
    student,
    title,
    message,
    notification_type,
    scholarship=None,
    document=None,
    application=None,
    dedupe_key="",
):
    """Create a notification for an ordinary student; idempotent when dedupe_key is set."""
    if not _is_regular_student(student):
        return None
    key = (dedupe_key or "").strip()
    if key:
        try:
            notification, _ = Notification.objects.get_or_create(
                student=student,
                dedupe_key=key,
                defaults={
                    "title": title,
                    "message": message,
                    "notification_type": notification_type,
                    "scholarship": scholarship,
                    "document": document,
                    "application": application,
                },
            )
            return notification
        except IntegrityError:
            return Notification.objects.get(student=student, dedupe_key=key)
    return Notification.objects.create(
        student=student,
        title=title,
        message=message,
        notification_type=notification_type,
        scholarship=scholarship,
        document=document,
        application=application,
    )


def notify_document_verification(document, *, previous_status):
    """Notify the document owner when verification status meaningfully changes."""
    status = document.verification_status
    if previous_status == status:
        return None
    profile = document.student_profile
    user = getattr(profile, "user", None)
    if not _is_regular_student(user):
        return None

    label = document.type_label(document.document_type)
    status_labels = {
        "Pending": ("Certificate verification pending", "Your certificate is awaiting verification."),
        "Approved": ("Certificate approved", "Your certificate was approved."),
        "Rejected": ("Certificate rejected", "Your certificate was rejected."),
    }
    title, base_message = status_labels.get(status, ("Certificate status updated", f"Status: {status}."))
    message = f"{label}: {base_message}"
    if status == "Rejected":
        remarks = (document.admin_remarks or "").strip()
        if remarks:
            message += f" Remarks: {remarks[:_REMARK_LIMIT]}"
    return create_notification(
        student=user,
        title=title,
        message=message,
        notification_type=Notification.Type.DOCUMENT_VERIFICATION,
        document=document,
    )


def notify_application_status_change(application, *, previous_status):
    """Notify the application owner when the application status meaningfully changes."""
    current_status = application.application_status
    if previous_status == current_status:
        return None
    # A newly created "Not Applied" tracking row is not a status change.
    if previous_status is None and current_status == "Not Applied":
        return None
    profile = application.student_profile
    user = getattr(profile, "user", None)
    if not _is_regular_student(user):
        return None

    scholarship_name = application.scholarship.name if application.scholarship_id else "a scholarship"
    return create_notification(
        student=user,
        title=f"Application status: {current_status}",
        message=f"Your application for {scholarship_name} is now {current_status}.",
        notification_type=Notification.Type.APPLICATION_STATUS,
        scholarship=application.scholarship if application.scholarship_id else None,
        application=application,
    )


def send_deadline_reminders(*, days=7, today=None):
    """Send idempotent deadline reminders to eligible students.

    No scheduler is configured; run via the management command or an external
    scheduler if desired. One reminder per student + scholarship deadline.
    """
    from scholarships.models import Scholarship

    days = max(0, int(days))
    today = today or timezone.localdate()
    deadline_scholarships = list(
        Scholarship.objects.filter(
            is_active=True,
            application_deadline__isnull=False,
            application_deadline__gte=today,
            application_deadline__lte=today + timedelta(days=days),
        )
    )
    if not deadline_scholarships:
        return 0

    created_count = 0
    for profile in StudentProfile.objects.select_related("user").all():
        user = profile.user
        if not _is_regular_student(user):
            continue
        for match in get_eligible_scholarships(profile, scholarships=deadline_scholarships):
            sch = match["scholarship"]
            key = f"deadline:{sch.pk}:{sch.application_deadline.isoformat()}"
            existing = Notification.objects.filter(student=user, dedupe_key=key).exists()
            if existing:
                continue
            notification = create_notification(
                student=user,
                title="Scholarship deadline reminder",
                message=(
                    f"You are eligible for {sch.name}. "
                    f"Application deadline: {sch.application_deadline.strftime('%d %b %Y')}."
                ),
                notification_type=Notification.Type.DEADLINE_REMINDER,
                scholarship=sch,
                dedupe_key=key,
            )
            if notification is not None:
                created_count += 1
    logger.info(
        "Deadline reminder run complete (today=%s, days=%s, scholarships=%s, created=%s)",
        today, days, len(deadline_scholarships), created_count,
    )
    return created_count


def mark_notification_read(notification):
    if not notification.is_read:
        notification.is_read = True
        notification.read_at = timezone.now()
        notification.save(update_fields=["is_read", "read_at"])
    return notification


def mark_all_notifications_read(student):
    return Notification.objects.filter(
        student=student,
        is_read=False,
    ).update(is_read=True, read_at=timezone.now())


def unread_notification_count(student):
    if not student or not student.is_authenticated:
        return 0
    return Notification.objects.filter(student=student, is_read=False).count()
