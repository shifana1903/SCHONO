from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import StudentProfileForm
from .services import get_or_create_profile_for_user


def _base_context(request, profile):
    return {
        "profile": profile,
        "profile_completion": profile.profile_completion_percent,
    }


@login_required
def student_details_view(request):
    profile = get_or_create_profile_for_user(request.user)
    if request.method == "POST":
        post = request.POST.copy()
        # Merge disability info into other_eligibility_info (template has separate fields).
        disability = (post.get("disability_info") or "").strip()
        other = (post.get("other_eligibility_info") or "").strip()
        if disability and disability.lower() not in other.lower():
            post["other_eligibility_info"] = (other + ("\n" if other else "") + f"Disability/Special category: {disability}").strip()
        # Ensure email defaults to account email if blank.
        if not post.get("email"):
            post["email"] = request.user.email or request.user.username
        form = StudentProfileForm(post, instance=profile)
        if form.is_valid():
            saved = form.save(commit=False)
            saved.user = request.user
            if not saved.full_name:
                saved.full_name = request.user.get_full_name() or request.user.username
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
    from documents.models import Document
    from documents.services import get_missing_supabase_settings, is_supabase_configured

    documents_by_type = {doc.document_type: doc for doc in Document.objects.filter(student_profile=profile)}
    document_rows = []
    for value, label in Document.DocumentType.choices:
        doc = documents_by_type.get(value)
        document_rows.append({
            "type": value,
            "label": label,
            "required": value in Document.required_type_values(),
            "document": doc,
        })

    context = {
        "page_id": "student_details",
        "page_title": "Student Registration & Documents — SCHONO",
        "active_nav": "student_details",
        "form": form,
        **_base_context(request, profile),
        "document_rows": document_rows,
        "supabase_configured": is_supabase_configured(),
        "missing_supabase_settings": get_missing_supabase_settings(),
    }
    from documents.services import student_has_all_required_documents_approved
    context["all_required_approved"] = student_has_all_required_documents_approved(profile)
    return render(request, "student_details.html", context)


@login_required
def profile_view(request):
    profile = get_or_create_profile_for_user(request.user)
    if request.method == "POST":
        post = request.POST.copy()
        disability = (post.get("disability_info") or "").strip()
        other = (post.get("other_eligibility_info") or "").strip()
        if disability and disability.lower() not in other.lower():
            post["other_eligibility_info"] = (other + ("\n" if other else "") + f"Disability/Special category: {disability}").strip()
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
    }
    return render(request, "profile.html", context)


@login_required
def dashboard_view(request):
    profile = get_or_create_profile_for_user(request.user)

    # Phase 4: required documents must be approved before entering the dashboard.
    # Staff/admin are allowed through for review tooling. Profile editing remains unlocked.
    if not (request.user.is_staff or request.user.is_superuser):
        from documents.services import student_has_all_required_documents_approved

        if not student_has_all_required_documents_approved(profile):
            messages.warning(
                request,
                "Please upload and get all required certificates approved before opening the dashboard.",
            )
            from django.urls import reverse
            return redirect(reverse("student_details") + "?step=5")

    # Real DB counts.
    scholarship_count = 0
    saved_count = 0
    application_count = 0
    pending_docs_count = 0
    unread_notifications_count = 0
    eligible_count = 0
    upcoming_deadlines = []
    recent_saved = []
    recent_applications = []
    try:
        from scholarships.models import Scholarship
        from scholarships.services import check_eligibility
        active = Scholarship.objects.filter(is_active=True)
        scholarship_count = active.count()
        for sch in active:
            status, _ = check_eligibility(profile, sch)
            if status == "Eligible":
                eligible_count += 1
        from django.utils import timezone
        today = timezone.localdate()
        upcoming_deadlines = list(active.filter(application_deadline__gte=today).order_by("application_deadline")[:5])
    except Exception:
        pass
    try:
        from saved_scholarships.models import SavedScholarship
        saved_qs = SavedScholarship.objects.filter(student=request.user).select_related("scholarship")
        saved_count = saved_qs.count()
        recent_saved = list(saved_qs[:5])
    except Exception:
        pass
    try:
        from applications.models import Application
        app_qs = Application.objects.filter(student_profile=profile).select_related("scholarship")
        application_count = app_qs.exclude(application_status=Application.Status.NOT_APPLIED).count()
        recent_applications = list(app_qs[:5])
    except Exception:
        pass
    approved_docs_count = 0
    required_docs_count = 0
    try:
        from documents.models import Document
        pending_docs_count = Document.objects.filter(student_profile=profile, verification_status="Pending").count()
        required_types = Document.required_type_values()
        required_docs_count = len(required_types)
        approved_docs_count = Document.objects.filter(
            student_profile=profile,
            document_type__in=required_types,
            verification_status="Approved",
        ).count()
    except Exception:
        pass
    try:
        from notifications.models import Notification
        unread_notifications_count = Notification.objects.filter(student=request.user, is_read=False).count()
    except Exception:
        pass

    context = {
        "page_id": "dashboard",
        "page_title": "Student Dashboard - SCHONO",
        "active_nav": "dashboard",
        "form": None,
        **_base_context(request, profile),
        "scholarship_count": scholarship_count,
        "saved_count": saved_count,
        "application_count": application_count,
        "pending_docs_count": pending_docs_count,
        "approved_docs_count": approved_docs_count,
        "required_docs_count": required_docs_count,
        "unread_notifications_count": unread_notifications_count,
        "eligible_count": eligible_count,
        "upcoming_deadlines": upcoming_deadlines,
        "recent_saved": recent_saved,
        "recent_applications": recent_applications,
    }
    return render(request, "dashboard.html", context)
