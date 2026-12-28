import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from students.services import get_profile_for_user

from .forms import DocumentReviewForm, DocumentUploadForm
from .models import Document
from .services import (
    DocumentConfigurationError,
    DocumentStorageError,
    apply_document_verification,
    build_storage_path,
    can_review_documents,
    can_view_all_documents,
    create_signed_document_url,
    delete_document_from_supabase,
    get_missing_supabase_settings,
    get_signed_url_expiry,
    is_supabase_configured,
    upload_document_to_supabase,
)

logger = logging.getLogger(__name__)


def _student_or_403(request):
    """Return (profile, error_response) without creating a student profile."""
    profile = get_profile_for_user(request.user)
    if profile is not None:
        return profile, None
    if request.user.is_staff or request.user.is_superuser:
        return None, HttpResponseForbidden("Student document workflows are available to students only.")
    messages.error(request, "Please complete your student profile before uploading documents.")
    return None, redirect(reverse("student_details"))


def _can_access_document(user, document):
    if can_view_all_documents(user):
        return True
    return bool(
        user.is_authenticated
        and user.is_active
        and document.student_profile.user_id == user.id
    )


@login_required
@require_POST
def upload_document_view(request):
    profile, error_response = _student_or_403(request)
    if error_response is not None:
        return error_response
    form = DocumentUploadForm(request.POST, request.FILES)
    if not form.is_valid():
        error_text = " ".join(str(msg) for errs in form.errors.values() for msg in errs)
        messages.error(request, f"Document upload failed: {error_text}")
        return redirect(reverse("student_details") + "?step=5")

    doc_type = form.cleaned_data["document_type"]
    uploaded_file = form.cleaned_data["document"]
    meta = form.cleaned_data.get("upload_meta") or {}
    content_type = meta.get("content_type") or (uploaded_file.content_type or "application/octet-stream")
    storage_path = build_storage_path(
        user_id=request.user.id,
        document_type=doc_type,
        original_filename=uploaded_file.name,
    )

    existing = Document.objects.filter(student_profile=profile, document_type=doc_type).first()
    old_path = existing.storage_path if existing else None
    existing_id = existing.pk if existing else None
    try:
        upload_document_to_supabase(
            uploaded_file=uploaded_file,
            storage_path=storage_path,
            content_type=content_type,
        )
    except DocumentConfigurationError as exc:
        messages.error(request, str(exc))
        return redirect(reverse("student_details") + "?step=5")
    except (DocumentStorageError, ValidationError) as exc:
        messages.error(request, str(exc))
        return redirect(reverse("student_details") + "?step=5")

    # Save the database record atomically; if it fails, clean up the newly uploaded file.
    try:
        with transaction.atomic():
            # Replacing an existing document always resets it to Pending and clears prior review data.
            if existing:
                existing.original_filename = uploaded_file.name
                existing.storage_path = storage_path
                existing.content_type = content_type
                existing.file_size = meta.get("file_size", uploaded_file.size)
                existing.verification_status = Document.VerificationStatus.PENDING
                existing.admin_remarks = ""
                existing.reviewed_at = None
                existing.reviewed_by = None
                existing.save(update_fields=[
                    "original_filename", "storage_path", "content_type", "file_size",
                    "verification_status", "admin_remarks", "reviewed_at", "reviewed_by", "uploaded_at",
                ])
            else:
                Document.objects.create(
                    student_profile=profile,
                    document_type=doc_type,
                    original_filename=uploaded_file.name,
                    storage_path=storage_path,
                    content_type=content_type,
                    file_size=meta.get("file_size", uploaded_file.size),
                    verification_status=Document.VerificationStatus.PENDING,
                )
    except Exception:
        # Preserve full DB exception details in logs; report only a generic error to the user.
        logger.exception(
            "Document database save failed after Supabase upload "
            "(user_id=%s, document_type=%s, document_id=%s, storage_path=%s)",
            request.user.id, doc_type, existing_id, storage_path,
        )
        delete_document_from_supabase(storage_path, document_id=existing_id)
        messages.error(request, "Document upload failed while saving your record. Please try again.")
        return redirect(reverse("student_details") + "?step=5")

    if old_path:
        def _remove_old_file():
            try:
                delete_document_from_supabase(old_path, document_id=existing_id)
            except Exception:
                logger.exception(
                    "Old document cleanup callback failed (document_id=%s, storage_path=%s)",
                    existing_id, old_path,
                )

        # Only delete the old file after the database update has committed.
        transaction.on_commit(_remove_old_file)
        messages.success(request, "Document replaced successfully and returned to Pending verification.")
    else:
        messages.success(request, "Document uploaded successfully. Verification is now pending.")
    return redirect(reverse("student_details") + "?step=5")


@login_required
def document_list_view(request):
    profile, error_response = _student_or_403(request)
    if error_response is not None:
        return error_response
    docs = list(Document.objects.filter(student_profile=profile))
    by_type = {doc.document_type: doc for doc in docs}
    rows = []
    for value, label in Document.DocumentType.choices:
        doc = by_type.get(value)
        rows.append({
            "type": value,
            "label": label,
            "required": value in Document.required_type_values(),
            "document": doc,
        })
    context = {
        "page_id": "student_details",
        "page_title": "My Documents - SCHONO",
        "active_nav": "student_details",
        "document_rows": rows,
        "supabase_configured": is_supabase_configured(),
        "missing_settings": get_missing_supabase_settings(),
    }
    return render(request, "documents/my_documents.html", context)


@login_required
def document_detail_view(request, document_id):
    document = get_object_or_404(Document.objects.select_related("student_profile"), pk=document_id)
    if not _can_access_document(request.user, document):
        return HttpResponseForbidden("You do not have permission to view this document.")
    context = {
        "document": document,
        "can_review": can_review_documents(request.user),
    }
    return render(request, "documents/document_detail.html", context)


@login_required
@require_POST
def document_signed_url_view(request, document_id):
    document = get_object_or_404(Document, pk=document_id)
    if not _can_access_document(request.user, document):
        return JsonResponse({"error": "Forbidden"}, status=403)
    try:
        expiry = get_signed_url_expiry()
        signed_url = create_signed_document_url(document.storage_path, expires_in=expiry)
    except DocumentConfigurationError as exc:
        return JsonResponse({"error": str(exc)}, status=503)
    except DocumentStorageError as exc:
        return JsonResponse({"error": str(exc)}, status=502)
    return JsonResponse({"url": signed_url, "expires_in": expiry})


@login_required
def admin_document_review_list(request):
    if not can_review_documents(request.user):
        return HttpResponseForbidden("You do not have permission to review documents.")
    documents = Document.objects.select_related("student_profile", "student_profile__user").order_by(
        "verification_status", "-uploaded_at"
    )
    status_filter = request.GET.get("status", "")
    if status_filter in {choice.value for choice in Document.VerificationStatus}:
        documents = documents.filter(verification_status=status_filter)
    context = {
        "documents": documents,
        "status_filter": status_filter,
        "status_choices": Document.VerificationStatus.choices,
    }
    return render(request, "documents/admin_review_list.html", context)


@login_required
def admin_document_review_view(request, document_id):
    if not can_review_documents(request.user):
        return HttpResponseForbidden("You do not have permission to review documents.")
    document = get_object_or_404(
        Document.objects.select_related("student_profile", "student_profile__user"),
        pk=document_id,
    )
    if request.method == "POST":
        form = DocumentReviewForm(request.POST, instance=document)
        if form.is_valid():
            try:
                apply_document_verification(
                    document,
                    status=form.cleaned_data["verification_status"],
                    admin_remarks=form.cleaned_data.get("admin_remarks", ""),
                    reviewer=request.user,
                )
            except ValidationError as exc:
                if hasattr(exc, "message_dict"):
                    for field, errors in exc.message_dict.items():
                        for error in errors:
                            form.add_error(field if field in form.fields else None, error)
                else:
                    form.add_error(None, exc.messages)
            else:
                messages.success(request, "Document review saved.")
                return redirect("documents:admin_document_review_list")
    else:
        form = DocumentReviewForm(instance=document)
    context = {"document": document, "form": form}
    return render(request, "documents/admin_review_form.html", context)
