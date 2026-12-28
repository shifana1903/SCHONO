from django.conf import settings
from django.db import models


class SavedScholarship(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="saved_scholarships",
    )
    scholarship = models.ForeignKey(
        "scholarships.Scholarship",
        on_delete=models.CASCADE,
        related_name="saved_by",
    )
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-saved_at"]
        constraints = [
            models.UniqueConstraint(fields=["student", "scholarship"], name="uniq_saved_scholarship_per_student")
        ]
        indexes = [
            models.Index(fields=["student", "saved_at"], name="saved_student_saved_at_idx"),
        ]

    def __str__(self):
        return f"{self.student_id} -> {self.scholarship_id}"
