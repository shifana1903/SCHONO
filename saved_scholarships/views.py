from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import SavedScholarship


@login_required
def saved_scholarships_view(request):
    saved = (
        SavedScholarship.objects.filter(student=request.user)
        .select_related("scholarship")
        .order_by("-saved_at")
    )
    q = (request.GET.get("q") or "").strip().lower()
    items = list(saved)
    if q:
        items = [s for s in items if q in s.scholarship.name.lower() or q in s.scholarship.provider.lower() or q in (s.scholarship.category or "").lower()]
    context = {
        "page_id": "saved_scholarships",
        "page_title": "Saved Scholarships - SCHONO",
        "active_nav": "saved_scholarships",
        "saved_items": items,
        "query": request.GET.get("q", ""),
    }
    return render(request, "saved_scholarships.html", context)


@login_required
@require_POST
def remove_saved_view(request, scholarship_id):
    SavedScholarship.objects.filter(student=request.user, scholarship_id=scholarship_id).delete()
    messages.success(request, "Scholarship removed from saved list.")
    return redirect("saved_scholarships")
