from django.urls import path

from . import views

app_name = "documents"

urlpatterns = [
    path("student/documents/", views.document_list_view, name="student_documents"),
    path("student/documents/upload/", views.upload_document_view, name="student_document_upload"),
    path("student/documents/<int:document_id>/", views.document_detail_view, name="student_document_detail"),
    path("student/documents/<int:document_id>/signed-url/", views.document_signed_url_view, name="student_document_signed_url"),
    path("staff/documents/", views.admin_document_review_list, name="admin_document_review_list"),
    path("staff/documents/<int:document_id>/review/", views.admin_document_review_view, name="admin_document_review"),
]
