from django.contrib import admin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "student",
        "notification_type",
        "title",
        "is_read",
        "created_at",
        "read_at",
    )
    list_filter = ("notification_type", "is_read", "created_at")
    search_fields = ("student__email", "student__username", "title", "message")
    readonly_fields = ("created_at", "read_at")

    def has_add_permission(self, request):
        return False
