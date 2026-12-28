from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render

from .forms import StudentProfileForm
from .services import (
    get_profile_for_user,
    normalize_email,
    profile_completion_percent,
    student_only,
)


DISABILITY_INFO_PREFIX = "Disability/Special category: "


def _base_context(request, profile):
    return {
        "profile": profile,
        "profile_completion": profile_completion_percent(profile),
    }


def _split_disability_info(value):
    """Return (unrelated lines, stored disability selection) from other_eligibility_info."""
    disability = ""
    other_lines = []
    for line in (value or "").splitlines():
        stripped = line.strip()
        if stripped.lower().startswith(DISABILITY_INFO_PREFIX.lower()):
            disability = stripped[len(DISABILITY_INFO_PREFIX):].strip()
        else:
            other_lines.append(line)
    return "\n".join(other_lines).strip(), disability


def _merge_disability_info(post, *, has_disability_field=True):
    """Store the structured disability choice without duplicates or losing other notes."""
    if not has_disability_field or "disability_info" not in post:
        return
    disability = (post.get("disability_info") or "").strip()
    other_lines, _ = _split_disability_info(post.get("other_eligibility_info") or "")
    lines = [line for line in other_lines.splitlines() if line]
    if disability and disability.lower() != "no":
        lines.append(f"{DISABILITY_INFO_PREFIX}{disability}")
    post["other_eligibility_info"] = "\n".join(lines).strip()


def _document_context(profile):
    """Build real document rows and counts from the database (no external storage access)."""
    from documents.models import Document

    required_types = Document.required_type_values()
    documents_by_type = {doc.document_type: doc for doc in Document.objects.filter(student_profile=profile)}
    document_rows = []
    for value, label in Document.DocumentType.choices:
        doc = documents_by_type.get(value)
        document_rows.append({
            "type": value,
            "label": label,
            "required": value in required_types,
            "document": doc,
        })
    approved_docs_count = sum(
        1 for row in document_rows
        if row["required"] and row["document"] and row["document"].verification_status == Document.VerificationStatus.APPROVED
    )
    return {
        "document_rows": document_rows,
        "required_docs_count": len(required_types),
        "approved_docs_count": approved_docs_count,
    }


@login_required
def student_details_view(request):
    if request.user.is_staff or request.user.is_superuser:
        return HttpResponseForbidden("Student profile pages are available to students only.")
    profile = get_profile_for_user(request.user)
    if request.method == "POST":
        post = request.POST.copy()
        _merge_disability_info(post)
        # Ensure email defaults to the authoritative account email if blank.
        if not post.get("email"):
            post["email"] = request.user.email or request.user.username
        form = StudentProfileForm(post, instance=profile)
        if form.is_valid():
            saved = form.save(commit=False)
            saved.user = request.user
            saved.email = normalize_email(request.user.email) or saved.email or normalize_email(request.user.username)
            if not saved.full_name:
                saved.full_name = request.user.get_full_name() or request.user.username
            # Explicit profile completion on a valid POST; never created on GET.
            saved.save()

            # Phase 4: allow saving profiles without documents, but gate the dashboard
            # transition on all required certificates being approved.
            from documents.services import (
                get_missing_or_unapproved_required_documents,
                student_has_all_required_documents_approved,
            )

            messages.success(request, "Student details saved successfully.")
            if not student_has_all_required_documents_approved(saved):
                missing = get_missing_or_unapproved_required_documents(saved)
                messages.warning(
                    request,
                    "Profile saved. Dashboard access is locked until required documents are approved: "
                    + ", ".join(missing)
                    + ".",
                )
                from django.urls import reverse
                return redirect(reverse("student_details") + "?step=5")
            return redirect("dashboard")
        messages.error(request, "Please correct the highlighted fields and try again.")
    else:
        form = StudentProfileForm(instance=profile)

    # Phase 4: real document state for Step 5 (existing IDs/layout preserved).
    from documents.services import get_missing_supabase_settings, is_supabase_configured
    from documents.services import student_has_all_required_documents_approved

    unrelated_info, disability_selected = _split_disability_info(
        profile.other_eligibility_info if profile else ""
    )
    context = {
        "page_id": "student_details",
        "page_title": "Student Registration & Documents — SCHONO",
        "active_nav": "student_details",
        "form": form,
        **_base_context(request, profile),
        **_document_context(profile),
        "other_eligibility_without_disability": unrelated_info,
        "disability_selected": disability_selected,
        "supabase_configured": is_supabase_configured(),
        "missing_supabase_settings": get_missing_supabase_settings(),
        "all_required_approved": student_has_all_required_documents_approved(profile),
    }
    return render(request, "student_details.html", context)


@login_required
@student_only
def profile_view(request):
    profile = get_profile_for_user(request.user)
    if request.method == "POST":
        post = request.POST.copy()
        _merge_disability_info(post, has_disability_field=False)
        if not post.get("email"):
            post["email"] = request.user.email or profile.email or request.user.username
        form = StudentProfileForm(post, instance=profile)
        if form.is_valid():
            saved = form.save(commit=False)
            saved.user = request.user
            saved.save()
            messages.success(request, "Profile updated successfully.")
            return redirect("profile")
        messages.error(request, "Please correct the errors below.")
    else:
        form = StudentProfileForm(instance=profile)

    context = {
        "page_id": "profile",
        "page_title": "My Profile — SCHONO",
        "active_nav": "profile",
        "form": form,
        **_base_context(request, profile),
        **_document_context(profile),
    }
    return render(request, "profile.html", context)


@login_required
@student_only
def dashboard_view(request):
    profile = get_profile_for_user(request.user)

    # Phase 4: required documents must be approved before entering the dashboard.
    from django.urls import reverse
    from django.utils import timezone

    from applications.models import Application
    from documents.models import Document
    from documents.services import student_has_all_required_documents_approved
    from saved_scholarships.models import SavedScholarship
    from scholarships.models import Scholarship
    from scholarships.services import get_eligible_scholarships

    if not student_has_all_required_documents_approved(profile):
        messages.warning(
            request,
            "Please upload and get all required certificates approved before opening the dashboard.",
        )
        return redirect(reverse("student_details") + "?step=5")

    # Materialize active scholarships once; reuse for counts, eligibility, and deadlines.
    active_scholarships = list(Scholarship.objects.filter(is_active=True))
    scholarship_count = len(active_scholarships)
    today = timezone.localdate()

    eligible_matches = get_eligible_scholarships(profile, scholarships=active_scholarships)
    eligible_count = len(eligible_matches)
    eligible_scholarships = eligible_matches[:5]

    upcoming_deadlines = [
        sch for sch in active_scholarships
        if sch.application_deadline is not None and sch.application_deadline >= today
    ]
    upcoming_deadline_count = len(upcoming_deadlines)
    upcoming_deadlines = upcoming_deadlines[:5]

    saved_qs = (
        SavedScholarship.objects.filter(student=request.user)
        .select_related("scholarship")
        .order_by("-saved_at")
    )
    saved_count = saved_qs.count()
    recent_saved = list(saved_qs[:5])

    app_qs = Application.objects.filter(student_profile=profile).select_related("scholarship")
    applications = list(app_qs[:5])
    submitted_count = app_qs.exclude(application_status=Application.Status.NOT_APPLIED).count()
    pending_count = app_qs.filter(
        application_status__in=[Application.Status.APPLIED, Application.Status.UNDER_REVIEW]
    ).count()
    approved_count = app_qs.filter(application_status=Application.Status.APPROVED).count()
    rejected_count = app_qs.filter(application_status=Application.Status.REJECTED).count()

    required_types = Document.required_type_values()
    required_docs_count = len(required_types)
    approved_docs_count = Document.objects.filter(
        student_profile=profile,
        document_type__in=required_types,
        verification_status=Document.VerificationStatus.APPROVED,
    ).count()
    pending_docs_count = Document.objects.filter(
        student_profile=profile,
        verification_status=Document.VerificationStatus.PENDING,
    ).count()
    rejected_docs_count = Document.objects.filter(
        student_profile=profile,
        verification_status=Document.VerificationStatus.REJECTED,
    ).count()

    from notifications.models import Notification

    notification_qs = Notification.objects.filter(student=request.user).select_related(
        "scholarship",
        "document__student_profile",
        "application__student_profile",
    )
    unread_notifications_count = notification_qs.filter(is_read=False).count()
    recent_notifications = list(notification_qs[:5])
    notifications_available = True

    context = {
        "page_id": "dashboard",
        "page_title": "Student Dashboard - SCHONO",
        "active_nav": "dashboard",
        "form": None,
        **_base_context(request, profile),
        "scholarship_count": scholarship_count,
        "saved_count": saved_count,
        "application_count": submitted_count,
        "submitted_count": submitted_count,
        "pending_count": pending_count,
        "approved_count": approved_count,
        "rejected_count": rejected_count,
        "pending_docs_count": pending_docs_count,
        "rejected_docs_count": rejected_docs_count,
        "approved_docs_count": approved_docs_count,
        "required_docs_count": required_docs_count,
        "unread_notifications_count": unread_notifications_count,
        "notifications_available": notifications_available,
        "recent_notifications": recent_notifications,
        "eligible_count": eligible_count,
        "eligible_scholarships": eligible_scholarships,
        "upcoming_deadlines": upcoming_deadlines,
        "upcoming_deadline_count": upcoming_deadline_count,
        "recent_saved": recent_saved,
        "recent_applications": applications,
    }
    return render(request, "dashboard.html", context)
