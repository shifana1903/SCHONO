from django.contrib import admin, messages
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
    list_select_related = ("student_profile", "student_profile__user", "reviewed_by")
    fieldsets = (
        (None, {"fields": ("student_profile", "document_type", "original_filename", "storage_path", "content_type", "file_size")}),
        ("Verification", {"fields": ("verification_status", "admin_remarks", "reviewed_by", "reviewed_at")}),
        ("Timestamps", {"fields": ("created_at", "uploaded_at")}),
    )
    actions = ["approve_documents", "reject_documents"]

    @admin.action(description="Approve selected documents")
    def approve_documents(self, request, queryset):
        updated = queryset.update(
            verification_status=Document.VerificationStatus.APPROVED,
            reviewed_at=timezone.now(),
            reviewed_by=request.user,
        )
        self.message_user(request, f"{updated} document(s) approved.", level=messages.SUCCESS)

    @admin.action(description="Reject selected documents (requires individual remarks)")
    def reject_documents(self, request, queryset):
        # Rejection requires admin remarks per document (model/form validation rule).
        # Bulk update cannot safely collect per-document remarks, so do not partially update records.
        selected = queryset.count()
        self.message_user(
            request,
            (
                f"Bulk rejection was not applied to {selected} selected document(s). "
                "Rejection requires remarks for each document; open each document and reject it individually."
            ),
            level=messages.ERROR,
        )
