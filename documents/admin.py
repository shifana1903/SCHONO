from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.template.response import TemplateResponse

from .forms import DocumentAdminForm
from .models import Document
from .services import apply_document_verification, can_review_documents, resolve_document_verification


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    form = DocumentAdminForm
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

    def save_model(self, request, obj, form, change):
        resolved = resolve_document_verification(
            status=form.cleaned_data.get("verification_status"),
            admin_remarks=form.cleaned_data.get("admin_remarks", ""),
            reviewer=request.user,
        )
        obj.verification_status = resolved["verification_status"]
        obj.admin_remarks = resolved["admin_remarks"]
        obj.reviewed_by = resolved["reviewed_by"]
        obj.reviewed_at = resolved["reviewed_at"]
        super().save_model(request, obj, form, change)

    @admin.action(description="Approve selected documents")
    def approve_documents(self, request, queryset):
        if not can_review_documents(request.user):
            self.message_user(request, "You do not have permission to review documents.", level=messages.ERROR)
            return None
        updated = 0
        errors = []
        for document in queryset.select_related("student_profile"):
            try:
                with transaction.atomic():
                    apply_document_verification(
                        document,
                        status=Document.VerificationStatus.APPROVED,
                        admin_remarks="",
                        reviewer=request.user,
                    )
                updated += 1
            except ValidationError as exc:
                errors.append(f"#{document.pk}: {'; '.join(exc.messages)}")
        if updated:
            self.message_user(request, f"{updated} document(s) approved.", level=messages.SUCCESS)
        for error in errors:
            self.message_user(request, f"Approval skipped for {error}", level=messages.ERROR)

    @admin.action(description="Reject selected documents")
    def reject_documents(self, request, queryset):
        if not can_review_documents(request.user):
            self.message_user(request, "You do not have permission to review documents.", level=messages.ERROR)
            return None
        selected_ids = list(queryset.values_list("pk", flat=True))
        if not selected_ids:
            self.message_user(request, "No documents selected.", level=messages.WARNING)
            return None

        if request.POST.get("confirm_reject"):
            remarks = (request.POST.get("admin_remarks") or "").strip()
            if not remarks:
                context = {
                    **self.admin_site.each_context(request),
                    "title": "Reject selected documents",
                    "documents": queryset.select_related("student_profile", "student_profile__user"),
                    "action_name": "reject_documents",
                    "selected_ids": selected_ids,
                    "admin_remarks": remarks,
                    "error_message": "Rejection remarks are required when rejecting a document.",
                    "opts": self.model._meta,
                }
                return TemplateResponse(request, "admin/documents/document/reject_selected_confirmation.html", context)

            updated = 0
            errors = []
            for document in queryset.select_related("student_profile"):
                try:
                    with transaction.atomic():
                        apply_document_verification(
                            document,
                            status=Document.VerificationStatus.REJECTED,
                            admin_remarks=remarks,
                            reviewer=request.user,
                        )
                    updated += 1
                except ValidationError as exc:
                    errors.append(f"#{document.pk}: {'; '.join(exc.messages)}")
            if updated:
                self.message_user(request, f"{updated} document(s) rejected.", level=messages.SUCCESS)
            for error in errors:
                self.message_user(request, f"Rejection skipped for {error}", level=messages.ERROR)
            return None

        context = {
            **self.admin_site.each_context(request),
            "title": "Reject selected documents",
            "documents": queryset.select_related("student_profile", "student_profile__user"),
            "action_name": "reject_documents",
            "selected_ids": selected_ids,
            "admin_remarks": "",
            "error_message": "",
            "opts": self.model._meta,
        }
        return TemplateResponse(request, "admin/documents/document/reject_selected_confirmation.html", context)
