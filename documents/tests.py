import io
import os
import tempfile
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from documents.models import Document
from students.models import StudentProfile

from . import services


def make_pdf(name="certificate.pdf", size=None):
    content = b"%PDF-1.4\n%%EOF\n"
    if size is not None:
        content = content + b"x" * size
    return SimpleUploadedFile(name, content, content_type="application/pdf")


class DocumentModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="s@example.com", email="s@example.com", password="StrongPass123!")
        self.profile = StudentProfile.objects.create(user=self.user, full_name="Student", email="s@example.com")

    def test_default_status_is_pending_and_required_types(self):
        doc = Document.objects.create(
            student_profile=self.profile,
            document_type=Document.DocumentType.INCOME,
            original_filename="income.pdf",
            storage_path="students/1/income/income.pdf",
        )
        self.assertEqual(doc.verification_status, Document.VerificationStatus.PENDING)
        self.assertIn(Document.DocumentType.INCOME, Document.required_type_values())
        self.assertTrue(doc.is_required)

    def test_status_transitions(self):
        doc = Document.objects.create(
            student_profile=self.profile,
            document_type=Document.DocumentType.OTHER,
            original_filename="other.pdf",
            storage_path="students/1/other/other.pdf",
        )
        doc.verification_status = Document.VerificationStatus.REJECTED
        doc.admin_remarks = "Unclear scan"
        doc.save(update_fields=["verification_status", "admin_remarks"])
        doc.refresh_from_db()
        self.assertEqual(doc.verification_status, "Rejected")
        self.assertEqual(doc.admin_remarks, "Unclear scan")


class DocumentAuthAndUploadTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="owner@example.com", email="owner@example.com", password="StrongPass123!")
        self.other = User.objects.create_user(username="other@example.com", email="other@example.com", password="StrongPass123!")
        self.profile = StudentProfile.objects.create(user=self.user, full_name="Owner", email="owner@example.com")
        self.other_profile = StudentProfile.objects.create(user=self.other, full_name="Other", email="other@example.com")
        self.upload_url = reverse("documents:student_document_upload")

    def test_upload_requires_login(self):
        res = self.client.post(self.upload_url, {"document_type": "income", "document": make_pdf()})
        self.assertEqual(res.status_code, 302)
        self.assertIn(reverse("login"), res["Location"])
        self.assertEqual(Document.objects.count(), 0)

    @override_settings(SUPABASE_URL="https://example.supabase.co", SUPABASE_SECRET_KEY="sb_secret_test", SUPABASE_DOCUMENTS_BUCKET="student-documents")
    @patch("documents.services._get_client")
    def test_valid_upload_creates_pending_document(self, mock_client):
        self.client.force_login(self.user)
        res = self.client.post(self.upload_url, {"document_type": "income", "document": make_pdf()})
        self.assertEqual(res.status_code, 302)
        doc = Document.objects.get(student_profile=self.profile, document_type="income")
        self.assertEqual(doc.verification_status, "Pending")
        self.assertEqual(doc.original_filename, "certificate.pdf")
        self.assertTrue(doc.storage_path.startswith("students/"))
        bucket = mock_client.return_value.storage.from_.return_value
        bucket.upload.assert_called_once()

    def test_invalid_extension_rejected(self):
        self.client.force_login(self.user)
        upload = SimpleUploadedFile("virus.txt", b"hello", content_type="text/plain")
        res = self.client.post(self.upload_url, {"document_type": "income", "document": upload})
        self.assertEqual(res.status_code, 302)
        self.assertEqual(Document.objects.count(), 0)

    def test_invalid_mime_rejected(self):
        self.client.force_login(self.user)
        upload = SimpleUploadedFile("fake.pdf", b"%PDF-1.4", content_type="text/plain")
        res = self.client.post(self.upload_url, {"document_type": "income", "document": upload})
        self.assertEqual(res.status_code, 302)
        self.assertEqual(Document.objects.count(), 0)

    @override_settings(MAX_UPLOAD_SIZE_MB=5)
    def test_oversized_file_rejected(self):
        self.client.force_login(self.user)
        upload = make_pdf(size=5 * 1024 * 1024 + 1)
        res = self.client.post(self.upload_url, {"document_type": "income", "document": upload})
        self.assertEqual(res.status_code, 302)
        self.assertEqual(Document.objects.count(), 0)

    @override_settings(SUPABASE_URL="https://example.supabase.co", SUPABASE_SECRET_KEY="sb_secret_test")
    @patch("documents.services._get_client")
    def test_rejected_document_replacement_returns_to_pending(self, mock_client):
        self.client.force_login(self.user)
        doc = Document.objects.create(
            student_profile=self.profile,
            document_type="income",
            original_filename="old.pdf",
            storage_path="students/1/income/old.pdf",
            verification_status=Document.VerificationStatus.REJECTED,
            admin_remarks="Not readable",
        )
        res = self.client.post(self.upload_url, {"document_type": "income", "document": make_pdf("new.pdf")})
        self.assertEqual(res.status_code, 302)
        doc.refresh_from_db()
        self.assertEqual(doc.verification_status, "Pending")
        self.assertEqual(doc.admin_remarks, "")
        self.assertEqual(doc.original_filename, "new.pdf")

    @override_settings(SUPABASE_URL="", SUPABASE_SECRET_KEY="")
    def test_missing_configuration_does_not_create_document(self):
        self.client.force_login(self.user)
        res = self.client.post(self.upload_url, {"document_type": "income", "document": make_pdf()})
        self.assertEqual(res.status_code, 302)
        self.assertEqual(Document.objects.count(), 0)

    @override_settings(SUPABASE_URL="", SUPABASE_SECRET_KEY="")
    def test_missing_configuration_keeps_phase1_to3_pages_working(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("student_details")).status_code, 200)
        self.assertEqual(self.client.get(reverse("profile")).status_code, 200)

    def test_document_detail_owner_only(self):
        doc = Document.objects.create(
            student_profile=self.profile,
            document_type="income",
            original_filename="income.pdf",
            storage_path="students/1/income/income.pdf",
        )
        url = reverse("documents:student_document_detail", args=[doc.id])
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(url).status_code, 200)

    @override_settings(SUPABASE_URL="https://example.supabase.co", SUPABASE_SECRET_KEY="sb_secret_test")
    @patch("documents.views.create_signed_document_url", return_value="https://signed.example.com/file?token=abc")
    def test_authorized_signed_url_access(self, mock_url):
        doc = Document.objects.create(
            student_profile=self.profile,
            document_type="income",
            original_filename="income.pdf",
            storage_path="students/1/income/income.pdf",
        )
        url = reverse("documents:student_document_signed_url", args=[doc.id])
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(url).status_code, 403)
        self.client.force_login(self.user)
        res = self.client.post(url)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["url"], "https://signed.example.com/file?token=abc")


class AdminReviewTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(username="staff@example.com", email="staff@example.com", password="StrongPass123!", is_staff=True)
        self.student = User.objects.create_user(username="review@example.com", email="review@example.com", password="StrongPass123!")
        self.profile = StudentProfile.objects.create(user=self.student, full_name="Review Student", email="review@example.com")
        self.doc = Document.objects.create(
            student_profile=self.profile,
            document_type=Document.DocumentType.INCOME,
            original_filename="income.pdf",
            storage_path="students/1/income/income.pdf",
        )

    def test_staff_can_approve_document(self):
        self.client.force_login(self.staff)
        res = self.client.post(
            reverse("documents:admin_document_review", args=[self.doc.id]),
            {"verification_status": "Approved", "admin_remarks": "Verified manually"},
        )
        self.assertEqual(res.status_code, 302)
        self.doc.refresh_from_db()
        self.assertEqual(self.doc.verification_status, "Approved")
        self.assertEqual(self.doc.admin_remarks, "Verified manually")
        self.assertEqual(self.doc.reviewed_by, self.staff)

    def test_rejection_requires_remarks(self):
        self.client.force_login(self.staff)
        res = self.client.post(
            reverse("documents:admin_document_review", args=[self.doc.id]),
            {"verification_status": "Rejected", "admin_remarks": ""},
        )
        self.assertEqual(res.status_code, 200)
        self.doc.refresh_from_db()
        self.assertEqual(self.doc.verification_status, "Pending")


class ProgressionGateTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="gate@example.com", email="gate@example.com", password="StrongPass123!")
        self.profile = StudentProfile.objects.create(user=self.user, full_name="Gate", email="gate@example.com")
        self.client.force_login(self.user)

    def _approve_required(self):
        for doc_type in Document.required_type_values():
            Document.objects.create(
                student_profile=self.profile,
                document_type=doc_type,
                original_filename=f"{doc_type}.pdf",
                storage_path=f"students/1/{doc_type}/{doc_type}.pdf",
                verification_status=Document.VerificationStatus.APPROVED,
            )

    def test_dashboard_blocked_when_required_documents_missing(self):
        res = self.client.get(reverse("dashboard"))
        self.assertEqual(res.status_code, 302)
        self.assertIn(reverse("student_details"), res["Location"])

    def test_dashboard_allowed_when_all_required_approved(self):
        self._approve_required()
        res = self.client.get(reverse("dashboard"))
        self.assertEqual(res.status_code, 200)

    def test_profile_edit_allowed_without_documents(self):
        res = self.client.post(reverse("profile"), {"full_name": "Gate Updated", "email": "gate@example.com"}, follow=True)
        self.assertEqual(res.status_code, 200)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.full_name, "Gate Updated")
