from django.contrib import admin

from .models import SavedScholarship


@admin.register(SavedScholarship)
class SavedScholarshipAdmin(admin.ModelAdmin):
    list_display = ("student", "scholarship", "saved_at")
    search_fields = ("student__username", "student__email", "scholarship__name")
    list_filter = ("saved_at",)
    list_select_related = ("student", "scholarship")
