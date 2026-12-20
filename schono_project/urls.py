"""
URL configuration for schono_project (10 frontend pages).
"""

from django.urls import path
from . import views

urlpatterns = [
    # Page 1 – Home Page
    path("", views.HomeView.as_view(), name="home"),

    # Page 2 – Login / Sign Up
    path("login/", views.LoginView.as_view(), name="login"),
    path("signup/", views.LoginView.as_view(extra_context={"initial_auth_mode": "signup"}), name="signup"),

    # Page 3 – Student Details & Certificate Verification
    path("student-details/", views.StudentDetailsView.as_view(), name="student_details"),

    # Page 4 – Student Dashboard
    path("dashboard/", views.DashboardView.as_view(), name="dashboard"),

    # Page 5 – Student Profile
    path("profile/", views.ProfileView.as_view(), name="profile"),

    # Page 6 – Scholarship Search
    path("scholarships/", views.ScholarshipSearchView.as_view(), name="scholarship_search"),

    # Page 7 – Scholarship Details & Eligibility
    path("scholarships/details/", views.ScholarshipDetailsView.as_view(), name="scholarship_details"),
    path("scholarships/<int:scholarship_id>/", views.ScholarshipDetailsView.as_view(), name="scholarship_detail_by_id"),

    # Page 8 – AI Recommendations
    path("recommendations/", views.RecommendationsView.as_view(), name="recommendations"),

    # Page 9 – Saved Scholarships
    path("saved-scholarships/", views.SavedScholarshipsView.as_view(), name="saved_scholarships"),

    # Page 10 – Notifications & Application Tracking
    path("notifications/", views.NotificationsTrackingView.as_view(default_tab="notifications"), name="notifications"),
    path("application-tracking/", views.NotificationsTrackingView.as_view(default_tab="tracking"), name="application_tracking"),
]
