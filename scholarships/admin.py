from django.contrib import admin

from .models import Scholarship


@admin.register(Scholarship)
class ScholarshipAdmin(admin.ModelAdmin):
    list_display = ("name", "provider", "category", "amount", "education_level", "application_deadline", "is_active")
    list_filter = ("is_active", "provider_type", "category", "education_level")
    search_fields = ("name", "provider", "category", "description")
    ordering = ("-created_at",)
    list_editable = ("is_active",)
