from django.urls import reverse

from .models import Notification

_RECENT_LIMIT = 5


def notification_shell(request):
    """Provide real badge/list data to the shell for authenticated students."""
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated or user.is_staff or user.is_superuser:
        return {
            "server_notifications": True,
            "unread_notification_count": 0,
            "recent_notifications": [],
            "notification_center_url": reverse("notifications"),
            "notification_mark_all_url": reverse("notifications:mark_all_read"),
        }
    recent = list(
        Notification.objects.filter(student=user)
        .select_related(
            "scholarship",
            "document__student_profile",
            "application__student_profile",
        )[:_RECENT_LIMIT]
    )
    unread_count = Notification.objects.filter(student=user, is_read=False).count()
    return {
        "server_notifications": True,
        "unread_notification_count": unread_count,
        "recent_notifications": recent,
        "notification_center_url": reverse("notifications"),
        "notification_mark_all_url": reverse("notifications:mark_all_read"),
    }
