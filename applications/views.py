from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from scholarships.models import Scholarship
from students.services import get_profile_for_user, student_only

from .forms import ApplicationTrackingForm
from .models import Application


@login_required
@require_POST
@student_only
def track_application_view(request, scholarship_id):
    profile = get_profile_for_user(request.user)
    scholarship = get_object_or_404(Scholarship, pk=scholarship_id, is_active=True)

    app, _ = Application.objects.get_or_create(student_profile=profile, scholarship=scholarship)
    form = ApplicationTrackingForm(request.POST, instance=app)
    if form.is_valid():
        form.save()
        messages.success(request, "Application tracking updated.")
    else:
        for error in form.errors.values():
            messages.error(request, " ".join(error))
    return redirect("scholarship_detail_by_id", scholarship_id=scholarship.id)
