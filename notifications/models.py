from django.conf import settings
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme


class Notification(models.Model):
    class Type(models.TextChoices):
        DOCUMENT_VERIFICATION = "document_verification", "Document Verification"
        APPLICATION_STATUS = "application_status", "Application Status"
        DEADLINE_REMINDER = "deadline_reminder", "Deadline Reminder"

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=30, choices=Type.choices)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    scholarship = models.ForeignKey(
        "scholarships.Scholarship",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notifications",
    )
    document = models.ForeignKey(
        "documents.Document",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notifications",
    )
    application = models.ForeignKey(
        "applications.Application",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notifications",
    )
    # Non-empty for idempotent reminders (unique per student + key).
    dedupe_key = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(
                fields=["student", "is_read", "-created_at"],
                name="notif_student_read_created_idx",
            ),
            models.Index(
                fields=["student", "notification_type", "-created_at"],
                name="notif_student_type_created_idx",
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "dedupe_key"],
                condition=Q(dedupe_key__gt=""),
                name="uniq_notification_dedupe_per_student",
            )
        ]

    def __str__(self):
        return f"{self.student_id} - {self.notification_type} - {self.title}"

    def get_destination_url(self, *, allowed_hosts=None):
        """Return a validated same-host destination when a valid target exists."""
        url = ""
        if self.scholarship_id and self.scholarship is not None:
            url = reverse("scholarship_detail_by_id", args=[self.scholarship_id])
        elif self.document_id and self.document is not None and self.document.student_profile.user_id == self.student_id:
            url = reverse("documents:student_document_detail", args=[self.document_id])
        elif self.application_id and self.application is not None and self.application.student_profile.user_id == self.student_id:
            url = reverse("application_tracking") + "?tab=tracking"
        if not url:
            return ""
        if allowed_hosts is not None and not url_has_allowed_host_and_scheme(
            url, allowed_hosts=allowed_hosts
        ):
            return ""
        return url
