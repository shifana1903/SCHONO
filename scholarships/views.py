from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from students.services import get_profile_for_user

from .forms import ScholarshipFilterForm
from .models import Scholarship
from .services import check_eligibility, filter_scholarships


def _safe_redirect_url(request, fallback):
    candidate = request.POST.get("next") or request.META.get("HTTP_REFERER") or fallback
    if url_has_allowed_host_and_scheme(candidate, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return candidate
    return fallback


def scholarship_search_view(request):
    form = ScholarshipFilterForm(request.GET)
    params = form.cleaned_data if form.is_valid() else {}
    qs = Scholarship.objects.filter(is_active=True)
    qs = filter_scholarships(qs, params).order_by("application_deadline", "name")
    paginator = Paginator(qs, 9)
    page_obj = paginator.get_page(request.GET.get("page"))

    saved_ids = set()
    if request.user.is_authenticated:
        from saved_scholarships.models import SavedScholarship
        saved_ids = set(
            SavedScholarship.objects.filter(student=request.user).values_list("scholarship_id", flat=True)
        )

    context = {
        "page_id": "scholarship_search",
        "page_title": "Scholarship Search - SCHONO",
        "active_nav": "scholarship_search",
        "page_obj": page_obj,
        "scholarships": page_obj.object_list,
        "saved_ids": saved_ids,
        "filter_form": form,
        "filters": {key: request.GET.get(key, "") for key in ("q", "category", "education_level", "state", "max_amount", "deadline")},
        "categories": Scholarship.objects.filter(is_active=True).order_by("category").values_list("category", flat=True).distinct(),
    }
    return render(request, "scholarship_search.html", context)


def scholarship_detail_view(request, scholarship_id):
    scholarship = get_object_or_404(Scholarship, pk=scholarship_id, is_active=True)
    eligibility_status = None
    eligibility_reasons = []
    is_saved = False
    application = None

    if request.user.is_authenticated:
        profile = get_profile_for_user(request.user)
        if profile is not None:
            eligibility_status, eligibility_reasons = check_eligibility(profile, scholarship)
            from applications.models import Application
            application = Application.objects.filter(student_profile=profile, scholarship=scholarship).first()
        from saved_scholarships.models import SavedScholarship
        is_saved = SavedScholarship.objects.filter(student=request.user, scholarship=scholarship).exists()

    from applications.models import Application
    context = {
        "page_id": "scholarship_details",
        "page_title": f"{scholarship.name} - SCHONO",
        "active_nav": "scholarship_search",
        "scholarship": scholarship,
        "scholarship_id": scholarship.id,
        "eligibility_status": eligibility_status,
        "eligibility_reasons": eligibility_reasons,
        "is_saved": is_saved,
        "application": application,
        "application_status_choices": Application.Status.choices,
    }
    return render(request, "scholarship_details.html", context)


@login_required
@require_POST
def save_scholarship_view(request, scholarship_id):
    scholarship = get_object_or_404(Scholarship, pk=scholarship_id, is_active=True)
    from saved_scholarships.models import SavedScholarship
    obj, created = SavedScholarship.objects.get_or_create(student=request.user, scholarship=scholarship)
    if created:
        messages.success(request, "Scholarship saved.")
    else:
        messages.info(request, "This scholarship is already saved.")
    return redirect(_safe_redirect_url(request, reverse("saved_scholarships")))


@login_required
@require_POST
def remove_saved_scholarship_view(request, scholarship_id):
    from saved_scholarships.models import SavedScholarship
    SavedScholarship.objects.filter(student=request.user, scholarship_id=scholarship_id).delete()
    messages.success(request, "Scholarship removed from saved list.")
    return redirect(_safe_redirect_url(request, reverse("saved_scholarships")))
