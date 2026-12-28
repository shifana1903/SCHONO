"""
URL configuration for schono_project.

Preserves existing frontend page routes/names. Backend app routes are added
incrementally; admin is enabled for management.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from accounts import views as account_views
from applications import views as application_views
from saved_scholarships import views as saved_scholarship_views
from scholarships import views as scholarship_views
from students import views as student_views
from . import views

urlpatterns = [
    path("admin/", admin.site.urls),

    # Page 1 – Home Page
    path("", views.HomeView.as_view(), name="home"),

    # Page 2 – Login / Sign Up (real Django auth; URL names preserved)
    path("login/", account_views.login_view, name="login"),
    path("signup/", account_views.signup_view, name="signup"),
    path("logout/", account_views.logout_view, name="logout"),

    # Password reset (Django built-in workflow, styled templates)
    path("password-reset/", account_views.SchonoPasswordResetView.as_view(), name="password_reset"),
    path("password-reset/done/", account_views.SchonoPasswordResetDoneView.as_view(), name="password_reset_done"),
    path("reset/<uidb64>/<token>/", account_views.SchonoPasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("reset/done/", account_views.SchonoPasswordResetCompleteView.as_view(), name="password_reset_complete"),

    # Page 3 – Student Details & Certificate Verification
    path("student-details/", student_views.student_details_view, name="student_details"),

    # Phase 4 - Secure document upload, review and signed access
    path("documents/", include("documents.urls")),

    # Page 4 – Student Dashboard
    path("dashboard/", student_views.dashboard_view, name="dashboard"),

    # Page 5 – Student Profile
    path("profile/", student_views.profile_view, name="profile"),

    # Page 6 - Scholarship Search
    path("scholarships/", scholarship_views.scholarship_search_view, name="scholarship_search"),

    # Page 7 - Scholarship Details & Eligibility
    path("scholarships/details/", scholarship_views.scholarship_search_view, name="scholarship_details"),
    path("scholarships/<int:scholarship_id>/", scholarship_views.scholarship_detail_view, name="scholarship_detail_by_id"),
    path("scholarships/<int:scholarship_id>/save/", scholarship_views.save_scholarship_view, name="scholarship_save"),
    path("scholarships/<int:scholarship_id>/unsave/", scholarship_views.remove_saved_scholarship_view, name="scholarship_unsave"),
    path("scholarships/<int:scholarship_id>/track/", application_views.track_application_view, name="application_track"),

    # Page 8 - AI Recommendations (existing page preserved)
    path("recommendations/", views.RecommendationsView.as_view(), name="recommendations"),

    # Page 9 - Saved Scholarships
    path("saved-scholarships/", saved_scholarship_views.saved_scholarships_view, name="saved_scholarships"),

    # Page 10 – Notifications & Application Tracking
    path("notifications/actions/", include("notifications.urls")),
    path("notifications/", views.NotificationsTrackingView.as_view(default_tab="notifications"), name="notifications"),
    path("application-tracking/", views.NotificationsTrackingView.as_view(default_tab="tracking"), name="application_tracking"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
