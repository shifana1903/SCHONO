from django.contrib import admin
from django.utils import timezone

from .models import Document


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "student_profile",
        "document_type",
        "verification_status",
        "uploaded_at",
        "reviewed_by",
    )
    list_filter = ("verification_status", "document_type", "uploaded_at")
    search_fields = (
        "student_profile__full_name",
        "student_profile__user__username",
        "student_profile__user__email",
        "original_filename",
    )
    readonly_fields = ("storage_path", "created_at", "uploaded_at", "reviewed_at")
    fieldsets = (
        (None, {"fields": ("student_profile", "document_type", "original_filename", "storage_path", "content_type", "file_size")}),
        ("Verification", {"fields": ("verification_status", "admin_remarks", "reviewed_by", "reviewed_at")}),
        ("Timestamps", {"fields": ("created_at", "uploaded_at")}),
    )
    actions = ["approve_documents", "reject_documents"]

    @admin.action(description="Approve selected documents")
    def approve_documents(self, request, queryset):
        queryset.update(
            verification_status=Document.VerificationStatus.APPROVED,
            reviewed_at=timezone.now(),
            reviewed_by=request.user,
        )

    @admin.action(description="Reject selected documents")
    def reject_documents(self, request, queryset):
        queryset.update(
            verification_status=Document.VerificationStatus.REJECTED,
            reviewed_at=timezone.now(),
            reviewed_by=request.user,
        )
