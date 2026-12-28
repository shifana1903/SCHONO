import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

logger = logging.getLogger(__name__)

from students.services import get_or_create_profile_for_user

from .forms import DocumentReviewForm, DocumentUploadForm
from .models import Document
from .services import (
    DocumentConfigurationError,
    DocumentStorageError,
    build_storage_path,
    create_signed_document_url,
    delete_document_from_supabase,
    get_missing_supabase_settings,
    is_supabase_configured,
    upload_document_to_supabase,
)


def _student_or_403(request):
    profile = get_or_create_profile_for_user(request.user)
    return profile, None


def _can_access_document(user, document):
    if user.is_superuser or user.is_staff:
        return True
    return document.student_profile.user_id == user.id


@login_required
@require_POST
def upload_document_view(request):
    profile, _ = _student_or_403(request)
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

    # Replacing an existing document always resets it to Pending and clears prior review data.
    # DB update is atomic; the newly uploaded file is cleaned up if the DB write fails.
    old_path = existing.storage_path if existing else None
    try:
        with transaction.atomic():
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
        logger.exception("Document DB update failed after storage upload; attempting cleanup of newly uploaded object.")
        delete_document_from_supabase(storage_path)
        messages.error(request, "Document upload failed while saving metadata. Please try again.")
        return redirect(reverse("student_details") + "?step=5")

    # DB commit succeeded. Remove the old replaced object best-effort (orphan is less harmful than losing active record).
    if old_path and old_path != storage_path:
        def _cleanup_old():
            if not delete_document_from_supabase(old_path):
                logger.warning("Old replaced document could not be cleaned up from storage (active DB record is correct).")

        transaction.on_commit(_cleanup_old)

    if existing:
        messages.success(request, "Document replaced successfully and returned to Pending verification.")
    else:
        messages.success(request, "Document uploaded successfully. Verification is now pending.")
    return redirect(reverse("student_details") + "?step=5")


@login_required
def document_list_view(request):
    profile, _ = _student_or_403(request)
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
        "can_review": request.user.is_staff or request.user.is_superuser,
    }
    return render(request, "documents/document_detail.html", context)


@login_required
@require_POST
def document_signed_url_view(request, document_id):
    document = get_object_or_404(Document, pk=document_id)
    if not _can_access_document(request.user, document):
        return JsonResponse({"error": "Forbidden"}, status=403)
    try:
        signed_url = create_signed_document_url(document.storage_path)
    except DocumentConfigurationError as exc:
        return JsonResponse({"error": str(exc)}, status=503)
    except DocumentStorageError as exc:
        return JsonResponse({"error": str(exc)}, status=502)
    return JsonResponse({"url": signed_url, "expires_in": 300})


def _is_reviewer(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)


@login_required
@user_passes_test(_is_reviewer)
def admin_document_review_list(request):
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
@user_passes_test(_is_reviewer)
def admin_document_review_view(request, document_id):
    document = get_object_or_404(
        Document.objects.select_related("student_profile", "student_profile__user"),
        pk=document_id,
    )
    if request.method == "POST":
        form = DocumentReviewForm(request.POST, instance=document)
        if form.is_valid():
            updated = form.save(commit=False)
            updated.reviewed_at = timezone.now()
            updated.reviewed_by = request.user
            updated.save(update_fields=[
                "verification_status", "admin_remarks", "reviewed_at", "reviewed_by"
            ])
            messages.success(request, "Document review saved.")
            return redirect("documents:admin_document_review_list")
    else:
        form = DocumentReviewForm(instance=document)
    context = {"document": document, "form": form}
    return render(request, "documents/admin_review_form.html", context)
