from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .models import SavedScholarship


@login_required
def saved_scholarships_view(request):
    saved = (
        SavedScholarship.objects.filter(student=request.user)
        .select_related("scholarship")
        .order_by("-saved_at")
    )
    query = (request.GET.get("q") or "").strip()
    if query:
        saved = saved.filter(
            Q(scholarship__name__icontains=query)
            | Q(scholarship__provider__icontains=query)
            | Q(scholarship__category__icontains=query)
        )
    paginator = Paginator(saved, 9)
    page_obj = paginator.get_page(request.GET.get("page"))
    context = {
        "page_id": "saved_scholarships",
        "page_title": "Saved Scholarships - SCHONO",
        "active_nav": "saved_scholarships",
        "saved_items": page_obj.object_list,
        "page_obj": page_obj,
        "query": query,
    }
    return render(request, "saved_scholarships.html", context)


@login_required
@require_POST
def remove_saved_view(request, scholarship_id):
    SavedScholarship.objects.filter(student=request.user, scholarship_id=scholarship_id).delete()
    messages.success(request, "Scholarship removed from saved list.")
    return redirect("saved_scholarships")
