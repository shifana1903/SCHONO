"""
Django views for SCHONO frontend pages.

Template views render the existing frontend templates. Auth-required pages are
protected with Django's LoginRequiredMixin (real session authentication).
"""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponseForbidden
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import TemplateView


class SchonoPageView(TemplateView):
    """Base TemplateView attaching page metadata for navigation and Help."""

    page_id = "home"
    page_title = "SCHONO — Smart Scholarship Finder Platform"
    active_nav = ""

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_id"] = self.page_id
        context["page_title"] = self.page_title
        context["active_nav"] = self.active_nav
        return context


class StudentProtectedView(LoginRequiredMixin, SchonoPageView):
    """Base view for authenticated student-portal pages."""

    login_url = "login"
    redirect_field_name = "next"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            from students.services import get_profile_for_user

            if request.user.is_staff or request.user.is_superuser:
                return HttpResponseForbidden("This student workflow is available to students only.")
            if get_profile_for_user(request.user) is None:
                messages.error(request, "Please complete your student profile before continuing.")
                return redirect("student_details")
        return super().dispatch(request, *args, **kwargs)


class HomeView(SchonoPageView):
    template_name = "home.html"
    page_id = "home"
    page_title = "SCHONO — Find the Right Scholarship. Achieve Your Dreams."
    active_nav = "home"


class LoginView(SchonoPageView):
    """Legacy template-only login view (kept for compatibility; auth uses accounts.views)."""

    template_name = "login.html"
    page_id = "login"
    page_title = "Login & Sign Up — SCHONO"
    active_nav = "login"


class StudentDetailsView(StudentProtectedView):
    template_name = "student_details.html"
    page_id = "student_details"
    page_title = "Student Registration & Documents — SCHONO"
    active_nav = "student_details"


class DashboardView(StudentProtectedView):
    template_name = "dashboard.html"
    page_id = "dashboard"
    page_title = "Student Dashboard — SCHONO"
    active_nav = "dashboard"


class ProfileView(StudentProtectedView):
    template_name = "profile.html"
    page_id = "profile"
    page_title = "My Profile — SCHONO"
    active_nav = "profile"


class ScholarshipSearchView(SchonoPageView):
    template_name = "scholarship_search.html"
    page_id = "scholarship_search"
    page_title = "Scholarship Search — SCHONO"
    active_nav = "scholarship_search"


class ScholarshipDetailsView(SchonoPageView):
    template_name = "scholarship_details.html"
    page_id = "scholarship_details"
    page_title = "Scholarship Details & Eligibility — SCHONO"
    active_nav = "scholarship_search"


class RecommendationsView(StudentProtectedView):
    template_name = "recommendations.html"
    page_id = "recommendations"
    page_title = "Eligible Scholarship Matches — SCHONO"
    active_nav = "recommendations"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from scholarships.models import Scholarship
        from scholarships.services import get_eligible_scholarships
        from students.services import get_profile_for_user

        profile = get_profile_for_user(self.request.user)
        context["profile"] = profile
        context["active_scholarship_count"] = Scholarship.objects.filter(is_active=True).count()
        context["eligible_matches"] = get_eligible_scholarships(profile) if profile is not None else []
        return context


class SavedScholarshipsView(StudentProtectedView):
    template_name = "saved_scholarships.html"
    page_id = "saved_scholarships"
    page_title = "Saved Scholarships — SCHONO"
    active_nav = "saved_scholarships"


class NotificationsTrackingView(StudentProtectedView):
    template_name = "notifications_tracking.html"
    page_id = "notifications_tracking"
    page_title = "Notifications & Application Tracking — SCHONO"
    active_nav = "notifications"
    default_tab = "notifications"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        tab = self.request.GET.get("tab", self.default_tab)
        if tab not in ("notifications", "tracking"):
            tab = self.default_tab
        context["initial_tab"] = tab
        if tab == "tracking":
            context["active_nav"] = "tracking"
        from applications.models import Application
        from notifications.models import Notification
        from students.services import get_profile_for_user

        profile = get_profile_for_user(self.request.user)
        context["applications"] = (
            list(Application.objects.filter(student_profile=profile).select_related("scholarship"))
            if profile is not None else []
        )

        unread_only = self.request.GET.get("filter") == "unread"
        notification_type = (self.request.GET.get("type") or "").strip()
        if notification_type not in Notification.Type.values:
            notification_type = ""
        notes = Notification.objects.filter(student=self.request.user).select_related(
            "scholarship",
            "document__student_profile",
            "application__student_profile",
        )
        if unread_only:
            notes = notes.filter(is_read=False)
        if notification_type:
            notes = notes.filter(notification_type=notification_type)
        context["notifications"] = list(notes[:100])
        context["unread_count"] = Notification.objects.filter(
            student=self.request.user, is_read=False
        ).count()
        context["unread_only"] = unread_only
        context["notification_type"] = notification_type
        context["notification_types"] = Notification.Type.choices
        context["mark_all_notifications_url"] = reverse("notifications:mark_all_read")
        return context
