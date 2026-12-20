"""
Template-only views for the SCHONO frontend pages.

These views strictly render HTML templates without implementing backend
business logic, database access, authentication, or AI/ML processing.
"""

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


class HomeView(SchonoPageView):
    template_name = "home.html"
    page_id = "home"
    page_title = "SCHONO — Find the Right Scholarship. Achieve Your Dreams."
    active_nav = "home"


class LoginView(SchonoPageView):
    template_name = "login.html"
    page_id = "login"
    page_title = "Login & Sign Up — SCHONO"
    active_nav = "login"


class StudentDetailsView(SchonoPageView):
    template_name = "student_details.html"
    page_id = "student_details"
    page_title = "Student Registration & Documents — SCHONO"
    active_nav = "student_details"


class DashboardView(SchonoPageView):
    template_name = "dashboard.html"
    page_id = "dashboard"
    page_title = "Student Dashboard — SCHONO"
    active_nav = "dashboard"


class ProfileView(SchonoPageView):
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


class RecommendationsView(SchonoPageView):
    template_name = "recommendations.html"
    page_id = "recommendations"
    page_title = "AI Recommendations — SCHONO"
    active_nav = "recommendations"


class SavedScholarshipsView(SchonoPageView):
    template_name = "saved_scholarships.html"
    page_id = "saved_scholarships"
    page_title = "Saved Scholarships — SCHONO"
    active_nav = "saved_scholarships"


class NotificationsTrackingView(SchonoPageView):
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
        return context
