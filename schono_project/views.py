"""
Django views for SCHONO frontend pages.

Template views render the existing frontend templates. Auth-required pages are
protected with Django's LoginRequiredMixin (real session authentication).
"""

import logging

from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView

logger = logging.getLogger(__name__)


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
    page_title = "AI Recommendations — SCHONO"
    active_nav = "recommendations"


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
        try:
            from students.models import StudentProfile
            from applications.models import Application
            profile = StudentProfile.objects.filter(user=self.request.user).first()
            if profile:
                context["applications"] = list(
                    Application.objects.filter(student_profile=profile).select_related("scholarship")
                )
            else:
                context["applications"] = []
        except Exception:
            logger.exception("Notifications/tracking: failed to load application records.")
            context["applications"] = []
        return context
