from django.conf import settings
from django.db import models


class Document(models.Model):
    class DocumentType(models.TextChoices):
        INCOME = "income", "Income Certificate"
        COMMUNITY = "community", "Community Certificate"
        ACADEMIC = "academic", "Academic Certificate"
        OTHER = "other", "Other Supporting Document"

    class VerificationStatus(models.TextChoices):
        PENDING = "Pending", "Pending"
        APPROVED = "Approved", "Approved"
        REJECTED = "Rejected", "Rejected"

    REQUIRED_TYPES = (
        DocumentType.INCOME,
        DocumentType.COMMUNITY,
        DocumentType.ACADEMIC,
    )

    student_profile = models.ForeignKey(
        "students.StudentProfile",
        on_delete=models.CASCADE,
        related_name="documents",
    )
    document_type = models.CharField(max_length=20, choices=DocumentType.choices)
    original_filename = models.CharField(max_length=255)
    storage_path = models.CharField(max_length=500)
    content_type = models.CharField(max_length=100, blank=True)
    file_size = models.PositiveIntegerField(default=0)
    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
        db_index=True,
    )
    admin_remarks = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_documents",
    )

    class Meta:
        ordering = ["document_type", "-uploaded_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["student_profile", "document_type"],
                name="uniq_document_per_type_per_student",
            )
        ]

    def __str__(self):
        return f"{self.student_profile_id} - {self.get_document_type_display()} ({self.verification_status})"

    @property
    def is_required(self):
        return self.document_type in {choice for choice in self.REQUIRED_TYPES}

    @classmethod
    def required_type_values(cls):
        return [choice.value for choice in cls.REQUIRED_TYPES]

    @classmethod
    def type_label(cls, value):
        return cls.DocumentType(value).label
