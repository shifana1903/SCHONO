from django.contrib.auth.decorators import login_required
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST
from django.utils.http import url_has_allowed_host_and_scheme

from students.services import student_only

from .models import Notification
from .services import mark_all_notifications_read, mark_notification_read

_NOTIFICATION_LIST_SELECT = (
    "scholarship",
    "document__student_profile",
    "application__student_profile",
)


def _validated_next(request):
    """Return (target, error_response); validate before mutating any state."""
    target = (request.POST.get("next") or request.GET.get("next") or "").strip()
    if not target:
        return "", None
    allowed_hosts = {request.get_host()}
    if not url_has_allowed_host_and_scheme(
        target, allowed_hosts=allowed_hosts, require_https=request.is_secure()
    ):
        return "", HttpResponseBadRequest("Invalid redirect destination.")
    return target, None


@login_required
@student_only
@require_GET
def notification_list_view(request):
    """List only the authenticated student's notifications with safe filters."""
    queryset = Notification.objects.filter(student=request.user).select_related(
        *_NOTIFICATION_LIST_SELECT
    )
    unread_only = request.GET.get("filter") == "unread"
    notification_type = (request.GET.get("type") or "").strip()
    if notification_type not in Notification.Type.values:
        notification_type = ""
    if unread_only:
        queryset = queryset.filter(is_read=False)
    if notification_type:
        queryset = queryset.filter(notification_type=notification_type)

    unread_count = Notification.objects.filter(student=request.user, is_read=False).count()
    context = {
        "notifications": list(queryset[:100]),
        "unread_count": unread_count,
        "unread_only": unread_only,
        "notification_type": notification_type,
        "notification_types": Notification.Type.choices,
        "page_title": "Notifications",
        "page_id": "notifications",
    }
    return render(request, "notifications/notification_list.html", context)


@login_required
@student_only
@require_POST
def mark_notification_read_view(request, notification_id):
    target, error_response = _validated_next(request)
    if error_response is not None:
        return error_response
    notification = get_object_or_404(
        Notification.objects.select_related(*_NOTIFICATION_LIST_SELECT),
        pk=notification_id,
        student=request.user,
    )
    mark_notification_read(notification)
    return redirect(target or reverse("notifications"))


@login_required
@student_only
@require_POST
def mark_all_notifications_read_view(request):
    target, error_response = _validated_next(request)
    if error_response is not None:
        return error_response
    mark_all_notifications_read(request.user)
    return redirect(target or reverse("notifications"))
