from django.contrib import admin

from .models import Application


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("student_profile", "scholarship", "application_status", "applied_date", "updated_at")
    list_filter = ("application_status", "applied_date", "updated_at")
    search_fields = ("student_profile__full_name", "student_profile__user__email", "scholarship__name", "application_reference_number")
    ordering = ("-updated_at",)
    list_select_related = ("student_profile", "student_profile__user", "scholarship")
