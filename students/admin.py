from django.contrib import admin

from .models import StudentProfile


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("full_name", "email", "phone_number", "college_name", "course", "current_academic_year", "updated_at")
    search_fields = ("full_name", "email", "phone_number", "college_name", "course", "department")
    list_filter = ("state", "college_type", "income_category", "community_category")
    readonly_fields = ("created_at", "updated_at")
