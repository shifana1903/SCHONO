from django.conf import settings
from django.db import models
from django.db.models import Q


class Application(models.Model):
    class Status(models.TextChoices):
        NOT_APPLIED = "Not Applied", "Not Applied"
        APPLIED = "Applied", "Applied"
        UNDER_REVIEW = "Under Review", "Under Review"
        APPROVED = "Approved", "Approved"
        REJECTED = "Rejected", "Rejected"

    student_profile = models.ForeignKey(
        "students.StudentProfile",
        on_delete=models.CASCADE,
        related_name="applications",
    )
    scholarship = models.ForeignKey(
        "scholarships.Scholarship",
        on_delete=models.CASCADE,
        related_name="applications",
    )
    application_status = models.CharField(max_length=30, choices=Status.choices, default=Status.NOT_APPLIED)
    applied_date = models.DateField(null=True, blank=True)
    application_reference_number = models.CharField(max_length=100, blank=True)
    student_remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(fields=["student_profile", "scholarship"], name="uniq_application_per_student_scholarship"),
            models.CheckConstraint(
                condition=Q(application_status__in=["Not Applied", "Applied", "Under Review", "Approved", "Rejected"]),
                name="applications_status_allowed",
            ),
        ]
        indexes = [
            models.Index(fields=["student_profile", "application_status"], name="app_profile_status_idx"),
            models.Index(fields=["student_profile", "updated_at"], name="app_profile_updated_idx"),
        ]

    def __str__(self):
        return f"{self.student_profile_id} - {self.scholarship_id} ({self.application_status})"
