import io
import os
import tempfile
from unittest.mock import patch

from django.contrib.auth.models import Permission, User
from django.core.exceptions import ValidationError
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


def make_png(name="certificate.png"):
    content = (
        b"\x89PNG\r\n\x1a\n"
        b"\x00\x00\x00\rIHDR"
        + b"\x00" * 12
        + b"\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    return SimpleUploadedFile(name, content, content_type="image/png")


def make_jpeg(name="certificate.jpg"):
    content = b"\xff\xd8\xff\xe0\x00\x10JFIF" + b"\x00" * 16 + b"\xff\xd9"
    return SimpleUploadedFile(name, content, content_type="image/jpeg")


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
        self.staff.user_permissions.set(
            Permission.objects.filter(codename__in=["view_document", "change_document"], content_type__app_label="documents")
        )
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
        # Approval clears stale/non-rejection remarks per verification consistency rules.
        self.assertEqual(self.doc.admin_remarks, "")
        self.assertEqual(self.doc.reviewed_by, self.staff)
        self.assertIsNotNone(self.doc.reviewed_at)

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


@override_settings(
    SUPABASE_URL="https://example.supabase.co",
    SUPABASE_SECRET_KEY="sb_secret_test",
    SUPABASE_DOCUMENTS_BUCKET="student-documents",
)
class DocumentStorageConsistencyTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="storage@example.com", email="storage@example.com", password="StrongPass123!")
        self.profile = StudentProfile.objects.create(user=self.user, full_name="Storage", email="storage@example.com")
        self.client.force_login(self.user)
        self.upload_url = reverse("documents:student_document_upload")

    def _existing_document(self):
        return Document.objects.create(
            student_profile=self.profile,
            document_type=Document.DocumentType.INCOME,
            original_filename="old.pdf",
            storage_path="students/1/income/old.pdf",
            content_type="application/pdf",
            file_size=123,
            verification_status=Document.VerificationStatus.APPROVED,
            admin_remarks="Verified",
        )

    @patch("documents.services._get_client")
    def test_successful_new_upload_creates_exactly_one_document(self, mock_client):
        res = self.client.post(self.upload_url, {"document_type": "income", "document": make_pdf()})
        self.assertEqual(res.status_code, 302)
        self.assertEqual(Document.objects.filter(student_profile=self.profile, document_type="income").count(), 1)
        bucket = mock_client.return_value.storage.from_.return_value
        self.assertEqual(bucket.upload.call_count, 1)
        bucket.remove.assert_not_called()

    @patch("documents.services._get_client")
    def test_supabase_upload_failure_creates_no_document(self, mock_client):
        from django.contrib.messages import get_messages

        bucket = mock_client.return_value.storage.from_.return_value
        bucket.upload.side_effect = RuntimeError("storage unavailable")
        res = self.client.post(self.upload_url, {"document_type": "income", "document": make_pdf()})
        self.assertEqual(res.status_code, 302)
        self.assertEqual(Document.objects.count(), 0)
        bucket.remove.assert_not_called()
        self.assertTrue(any("Unable to upload" in str(m) for m in get_messages(res.wsgi_request)))

    @patch("documents.models.Document.save", side_effect=RuntimeError("simulated DB failure"))
    @patch("documents.services._get_client")
    def test_database_creation_failure_triggers_cleanup_of_new_file(self, mock_client, mock_save):
        from django.contrib.messages import get_messages

        bucket = mock_client.return_value.storage.from_.return_value
        res = self.client.post(self.upload_url, {"document_type": "income", "document": make_pdf()})
        self.assertEqual(res.status_code, 302)
        self.assertEqual(Document.objects.count(), 0)
        self.assertEqual(bucket.upload.call_count, 1)
        bucket.remove.assert_called_once_with([bucket.upload.call_args[0][0]])
        self.assertTrue(any("failed while saving" in str(m) for m in get_messages(res.wsgi_request)))

    @patch("documents.models.Document.save", side_effect=RuntimeError("simulated DB failure"))
    @patch("documents.services._get_client")
    def test_cleanup_deletion_failure_is_logged_with_db_error_context(self, mock_client, mock_save):
        bucket = mock_client.return_value.storage.from_.return_value
        bucket.remove.side_effect = RuntimeError("cleanup unavailable")
        with self.assertLogs("documents", level="ERROR") as logs:
            res = self.client.post(self.upload_url, {"document_type": "income", "document": make_pdf()})
        self.assertEqual(res.status_code, 302)
        self.assertEqual(Document.objects.count(), 0)
        self.assertTrue(any("Document database save failed" in msg for msg in logs.output))
        self.assertTrue(any("Supabase document deletion failed" in msg for msg in logs.output))

    @patch("documents.services._get_client")
    def test_successful_replacement_updates_existing_document(self, mock_client):
        doc = self._existing_document()
        bucket = mock_client.return_value.storage.from_.return_value
        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post(self.upload_url, {"document_type": "income", "document": make_pdf("new.pdf")})
        self.assertEqual(res.status_code, 302)
        doc.refresh_from_db()
        self.assertEqual(doc.original_filename, "new.pdf")
        self.assertNotEqual(doc.storage_path, "students/1/income/old.pdf")
        self.assertEqual(doc.verification_status, Document.VerificationStatus.PENDING)
        self.assertEqual(doc.admin_remarks, "")
        self.assertIsNone(doc.reviewed_at)
        self.assertIsNone(doc.reviewed_by)
        self.assertEqual(bucket.upload.call_count, 1)
        bucket.remove.assert_called_once_with(["students/1/income/old.pdf"])

    @patch("documents.services._get_client")
    def test_replacement_db_failure_preserves_old_document_and_cleans_new_file(self, mock_client):
        doc = self._existing_document()
        bucket = mock_client.return_value.storage.from_.return_value
        with patch("documents.models.Document.save", side_effect=RuntimeError("simulated DB failure")):
            with self.captureOnCommitCallbacks(execute=True):
                res = self.client.post(self.upload_url, {"document_type": "income", "document": make_pdf("new.pdf")})
        self.assertEqual(res.status_code, 302)
        doc.refresh_from_db()
        self.assertEqual(doc.original_filename, "old.pdf")
        self.assertEqual(doc.storage_path, "students/1/income/old.pdf")
        self.assertEqual(doc.verification_status, Document.VerificationStatus.APPROVED)
        self.assertEqual(doc.admin_remarks, "Verified")
        self.assertEqual(bucket.upload.call_count, 1)
        new_path = bucket.upload.call_args[0][0]
        bucket.remove.assert_called_once_with([new_path])
        self.assertNotEqual(new_path, "students/1/income/old.pdf")

    @patch("documents.services._get_client")
    def test_replacement_deletes_old_file_only_after_database_commit(self, mock_client):
        doc = self._existing_document()
        bucket = mock_client.return_value.storage.from_.return_value
        with self.captureOnCommitCallbacks(execute=False) as callbacks:
            res = self.client.post(self.upload_url, {"document_type": "income", "document": make_pdf("new.pdf")})
        self.assertEqual(res.status_code, 302)
        doc.refresh_from_db()
        new_path = doc.storage_path
        self.assertNotEqual(new_path, "students/1/income/old.pdf")
        bucket.remove.assert_not_called()
        self.assertEqual(len(callbacks), 1)
        callbacks[0]()
        bucket.remove.assert_called_once_with(["students/1/income/old.pdf"])

    @patch("documents.services._get_client")
    def test_old_file_deletion_failure_does_not_undo_database_update(self, mock_client):
        from django.contrib.messages import get_messages

        doc = self._existing_document()
        bucket = mock_client.return_value.storage.from_.return_value
        bucket.remove.side_effect = RuntimeError("delete unavailable")
        with self.assertLogs("documents.services", level="ERROR") as logs:
            with self.captureOnCommitCallbacks(execute=True):
                res = self.client.post(self.upload_url, {"document_type": "income", "document": make_pdf("new.pdf")})
        self.assertEqual(res.status_code, 302)
        doc.refresh_from_db()
        self.assertEqual(doc.original_filename, "new.pdf")
        self.assertNotEqual(doc.storage_path, "students/1/income/old.pdf")
        self.assertEqual(doc.verification_status, Document.VerificationStatus.PENDING)
        self.assertTrue(any("replaced successfully" in str(m) for m in get_messages(res.wsgi_request)))
        self.assertTrue(any("Supabase document deletion failed" in msg for msg in logs.output))

    @override_settings(SUPABASE_URL="", SUPABASE_SECRET_KEY="")
    def test_delete_helper_logs_configuration_error_and_preserves_contract(self):
        from .services import delete_document_from_supabase

        with self.assertLogs("documents.services", level="ERROR") as logs:
            result = delete_document_from_supabase("students/1/income/old.pdf", document_id=7)
        self.assertIsNone(result)
        self.assertTrue(any("document_id=7" in msg for msg in logs.output))


class DocumentVerificationConsistencyTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            username="reviewstaff@example.com",
            email="reviewstaff@example.com",
            password="StrongPass123!",
            is_staff=True,
            is_superuser=True,
        )
        self.student = User.objects.create_user(username="vstudent@example.com", email="vstudent@example.com", password="StrongPass123!")
        self.profile = StudentProfile.objects.create(user=self.student, full_name="Verify Student", email="vstudent@example.com")
        self.doc = Document.objects.create(
            student_profile=self.profile,
            document_type=Document.DocumentType.INCOME,
            original_filename="income.pdf",
            storage_path="students/1/income/income.pdf",
            verification_status=Document.VerificationStatus.PENDING,
        )
        self.client.force_login(self.staff)

    def test_rejecting_document_without_remarks_fails(self):
        res = self.client.post(
            reverse("documents:admin_document_review", args=[self.doc.id]),
            {"verification_status": "Rejected", "admin_remarks": "   "},
        )
        self.assertEqual(res.status_code, 200)
        self.doc.refresh_from_db()
        self.assertEqual(self.doc.verification_status, "Pending")
        self.assertEqual(self.doc.admin_remarks, "")
        self.assertIsNone(self.doc.reviewed_by)
        self.assertIsNone(self.doc.reviewed_at)

    def test_rejecting_document_with_valid_remarks_succeeds(self):
        res = self.client.post(
            reverse("documents:admin_document_review", args=[self.doc.id]),
            {"verification_status": "Rejected", "admin_remarks": "  Unreadable scan  "},
        )
        self.assertEqual(res.status_code, 302)
        self.doc.refresh_from_db()
        self.assertEqual(self.doc.verification_status, "Rejected")
        self.assertEqual(self.doc.admin_remarks, "Unreadable scan")
        self.assertEqual(self.doc.reviewed_by, self.staff)
        self.assertIsNotNone(self.doc.reviewed_at)

    def test_approving_previously_rejected_document_clears_remarks(self):
        self.doc.verification_status = Document.VerificationStatus.REJECTED
        self.doc.admin_remarks = "Old rejection reason"
        self.doc.save(update_fields=["verification_status", "admin_remarks"])

        res = self.client.post(
            reverse("documents:admin_document_review", args=[self.doc.id]),
            {"verification_status": "Approved", "admin_remarks": "should not remain"},
        )
        self.assertEqual(res.status_code, 302)
        self.doc.refresh_from_db()
        self.assertEqual(self.doc.verification_status, "Approved")
        self.assertEqual(self.doc.admin_remarks, "")
        self.assertEqual(self.doc.reviewed_by, self.staff)
        self.assertIsNotNone(self.doc.reviewed_at)

    def test_setting_pending_clears_stale_rejection_remarks(self):
        self.doc.verification_status = Document.VerificationStatus.REJECTED
        self.doc.admin_remarks = "Old rejection reason"
        self.doc.save(update_fields=["verification_status", "admin_remarks"])

        res = self.client.post(
            reverse("documents:admin_document_review", args=[self.doc.id]),
            {"verification_status": "Pending", "admin_remarks": "stale"},
        )
        self.assertEqual(res.status_code, 302)
        self.doc.refresh_from_db()
        self.assertEqual(self.doc.verification_status, "Pending")
        self.assertEqual(self.doc.admin_remarks, "")
        self.assertEqual(self.doc.reviewed_by, self.staff)

    def test_invalid_verification_status_is_rejected(self):
        res = self.client.post(
            reverse("documents:admin_document_review", args=[self.doc.id]),
            {"verification_status": "Invalid", "admin_remarks": ""},
        )
        self.assertEqual(res.status_code, 200)
        self.doc.refresh_from_db()
        self.assertEqual(self.doc.verification_status, "Pending")

    def test_admin_form_reject_requires_remarks_and_approve_clears_remarks(self):
        from documents.forms import DocumentAdminForm

        reject_form = DocumentAdminForm(
            data={
                "student_profile": self.profile.pk,
                "document_type": self.doc.document_type,
                "original_filename": self.doc.original_filename,
                "storage_path": self.doc.storage_path,
                "content_type": "application/pdf",
                "file_size": 0,
                "verification_status": "Rejected",
                "admin_remarks": "",
            },
            instance=self.doc,
        )
        self.assertFalse(reject_form.is_valid())
        self.assertIn("admin_remarks", reject_form.errors)

        approve_form = DocumentAdminForm(
            data={
                "student_profile": self.profile.pk,
                "document_type": self.doc.document_type,
                "original_filename": self.doc.original_filename,
                "storage_path": self.doc.storage_path,
                "content_type": "application/pdf",
                "file_size": 0,
                "verification_status": "Approved",
                "admin_remarks": "old remark",
            },
            instance=self.doc,
        )
        self.assertTrue(approve_form.is_valid(), approve_form.errors)
        self.assertEqual(approve_form.cleaned_data["admin_remarks"], "")

    def test_admin_bulk_approve_clears_remarks_and_sets_audit_metadata(self):
        self.doc.verification_status = Document.VerificationStatus.REJECTED
        self.doc.admin_remarks = "Old rejection reason"
        self.doc.save(update_fields=["verification_status", "admin_remarks"])

        url = reverse("admin:documents_document_changelist")
        res = self.client.post(url, {
            "action": "approve_documents",
            "_selected_action": [str(self.doc.pk)],
        }, follow=True)
        self.assertEqual(res.status_code, 200)
        self.doc.refresh_from_db()
        self.assertEqual(self.doc.verification_status, "Approved")
        self.assertEqual(self.doc.admin_remarks, "")
        self.assertEqual(self.doc.reviewed_by, self.staff)
        self.assertIsNotNone(self.doc.reviewed_at)

    def test_admin_bulk_reject_requires_remarks_before_applying(self):
        url = reverse("admin:documents_document_changelist")

        # First step: action requests confirmation form.
        res = self.client.post(url, {
            "action": "reject_documents",
            "_selected_action": [str(self.doc.pk)],
        })
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Provide rejection remarks")
        self.doc.refresh_from_db()
        self.assertEqual(self.doc.verification_status, "Pending")

        # Confirm without remarks: still not applied.
        res = self.client.post(url, {
            "action": "reject_documents",
            "_selected_action": [str(self.doc.pk)],
            "confirm_reject": "yes",
            "admin_remarks": "",
        })
        self.assertEqual(res.status_code, 200)
        self.doc.refresh_from_db()
        self.assertEqual(self.doc.verification_status, "Pending")
        self.assertEqual(self.doc.admin_remarks, "")

        # Confirm with remarks: applied.
        res = self.client.post(url, {
            "action": "reject_documents",
            "_selected_action": [str(self.doc.pk)],
            "confirm_reject": "yes",
            "admin_remarks": "Missing signature",
        }, follow=True)
        self.assertEqual(res.status_code, 200)
        self.doc.refresh_from_db()
        self.assertEqual(self.doc.verification_status, "Rejected")
        self.assertEqual(self.doc.admin_remarks, "Missing signature")
        self.assertEqual(self.doc.reviewed_by, self.staff)
        self.assertIsNotNone(self.doc.reviewed_at)


class DocumentSecurityHardeningTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="secowner@example.com", email="secowner@example.com", password="StrongPass123!")
        self.other = User.objects.create_user(username="secother@example.com", email="secother@example.com", password="StrongPass123!")
        self.unauthorized_staff = User.objects.create_user(
            username="secstaff@example.com", email="secstaff@example.com", password="StrongPass123!", is_staff=True
        )
        self.authorized_staff = User.objects.create_user(
            username="secstaffok@example.com", email="secstaffok@example.com", password="StrongPass123!", is_staff=True
        )
        self.authorized_staff.user_permissions.set(
            Permission.objects.filter(codename__in=["view_document", "change_document"], content_type__app_label="documents")
        )
        self.superuser = User.objects.create_superuser(
            username="secsuper@example.com", email="secsuper@example.com", password="StrongPass123!"
        )
        self.profile = StudentProfile.objects.create(user=self.owner, full_name="Security Owner", email="secowner@example.com")
        self.doc = Document.objects.create(
            student_profile=self.profile,
            document_type=Document.DocumentType.INCOME,
            original_filename="income.pdf",
            storage_path="students/1/income/income.pdf",
            content_type="application/pdf",
        )
        self.upload_url = reverse("documents:student_document_upload")
        self.detail_url = reverse("documents:student_document_detail", args=[self.doc.pk])
        self.signed_url = reverse("documents:student_document_signed_url", args=[self.doc.pk])
        self.review_url = reverse("documents:admin_document_review", args=[self.doc.pk])
        self.review_list_url = reverse("documents:admin_document_review_list")

    # --- A. File signature validation ---

    def test_validate_accepts_valid_signatures_for_all_allowed_formats(self):
        from documents.services import validate_document_upload

        for upload in (make_pdf(), make_jpeg("a.jpg"), make_jpeg("a.jpeg"), make_png()):
            with self.subTest(name=upload.name):
                meta = validate_document_upload(upload)
                self.assertEqual(meta["file_size"], upload.size)
                self.assertIn(meta["content_type"], {"application/pdf", "image/jpeg", "image/png"})

    def test_validate_rejects_empty_malformed_and_truncated_files(self):
        from documents.services import validate_document_upload

        cases = [
            SimpleUploadedFile("empty.pdf", b"", content_type="application/pdf"),
            SimpleUploadedFile("malformed.pdf", b"not a real pdf %%EOF", content_type="application/pdf"),
            SimpleUploadedFile("truncated.pdf", b"%PDF-1.4\n", content_type="application/pdf"),
            SimpleUploadedFile("truncated.jpg", b"\xff\xd8\xff\xe0", content_type="image/jpeg"),
            SimpleUploadedFile("truncated.png", b"\x89PNG\r\n\x1a\n", content_type="image/png"),
        ]
        for upload in cases:
            with self.subTest(name=upload.name):
                with self.assertRaises(ValidationError):
                    validate_document_upload(upload)

    def test_validate_rejects_extension_mime_and_content_mismatches(self):
        from documents.services import validate_document_upload

        cases = [
            # PDF bytes disguised as PNG.
            SimpleUploadedFile("fake.png", make_pdf().read(), content_type="image/png"),
            # PNG bytes disguised as PDF.
            SimpleUploadedFile("fake.pdf", make_png().read(), content_type="application/pdf"),
            # Declared MIME disagrees with extension.
            SimpleUploadedFile("misdeclared.pdf", make_pdf().read(), content_type="image/jpeg"),
            # Executable/text content with allowed extension/MIME.
            SimpleUploadedFile("script.pdf", b"<script>alert(1)</script>%%EOF", content_type="application/pdf"),
        ]
        for upload in cases:
            with self.subTest(name=upload.name):
                with self.assertRaises(ValidationError):
                    validate_document_upload(upload)

    @override_settings(MAX_UPLOAD_SIZE_MB=5)
    def test_oversized_valid_signature_rejected(self):
        from documents.services import validate_document_upload

        upload = make_pdf(size=5 * 1024 * 1024 + 1)
        with self.assertRaisesMessage(ValidationError, "5 MB limit"):
            validate_document_upload(upload)

    @override_settings(SUPABASE_URL="https://example.supabase.co", SUPABASE_SECRET_KEY="sb_secret_test", SUPABASE_DOCUMENTS_BUCKET="student-documents")
    @patch("documents.services._get_client")
    def test_upload_form_rejects_forged_content_without_calling_storage(self, mock_client):
        self.client.force_login(self.owner)
        forged = SimpleUploadedFile("forged.pdf", b"<html>fake</html>%%EOF", content_type="application/pdf")
        res = self.client.post(self.upload_url, {"document_type": "income", "document": forged})
        self.assertEqual(res.status_code, 302)
        self.assertFalse(Document.objects.filter(student_profile=self.profile, document_type="income", original_filename="forged.pdf").exists())
        mock_client.assert_not_called()

    # --- B. Access permissions ---

    def test_student_access_only_own_document(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(self.detail_url).status_code, 200)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.detail_url).status_code, 403)

    @patch("documents.views.create_signed_document_url", return_value="https://signed.example.com/file?token=abc")
    def test_signed_url_access_matrix(self, mock_url):
        # Other student: denied.
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(self.signed_url).status_code, 403)
        # Staff without explicit permission: denied.
        self.client.force_login(self.unauthorized_staff)
        self.assertEqual(self.client.post(self.signed_url).status_code, 403)
        self.assertEqual(self.client.get(self.detail_url).status_code, 403)
        # Authorized staff and superuser: allowed.
        for user in (self.authorized_staff, self.superuser, self.owner):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                res = self.client.post(self.signed_url)
                self.assertEqual(res.status_code, 200)
                self.assertEqual(res.json()["url"], "https://signed.example.com/file?token=abc")
                self.assertEqual(self.client.get(self.detail_url).status_code, 200)

    def test_review_endpoints_require_explicit_permission(self):
        self.client.force_login(self.unauthorized_staff)
        self.assertEqual(self.client.get(self.review_list_url).status_code, 403)
        self.assertEqual(self.client.get(self.review_url).status_code, 403)
        res = self.client.post(self.review_url, {"verification_status": "Approved", "admin_remarks": ""})
        self.assertEqual(res.status_code, 403)
        self.doc.refresh_from_db()
        self.assertEqual(self.doc.verification_status, Document.VerificationStatus.PENDING)

        self.client.force_login(self.authorized_staff)
        self.assertEqual(self.client.get(self.review_list_url).status_code, 200)
        self.assertEqual(self.client.get(self.review_url).status_code, 200)
        self.client.force_login(self.superuser)
        self.assertEqual(self.client.get(self.review_list_url).status_code, 200)
        self.assertEqual(self.client.get(self.review_url).status_code, 200)

    # --- C. Configurable signed URL expiry ---

    def test_signed_url_expiry_default_and_configured(self):
        from django.conf import settings as django_settings

        from documents.services import create_signed_document_url, get_signed_url_expiry

        self.assertEqual(django_settings.SUPABASE_SIGNED_URL_EXPIRES_IN, 300)
        self.assertEqual(get_signed_url_expiry(), 300)

        with patch("documents.services._get_client") as mock_client:
            mock_client.return_value.storage.from_.return_value.create_signed_url.return_value = {
                "signedURL": "https://signed.example.com/file?token=abc"
            }
            signed = create_signed_document_url(self.doc.storage_path)
            self.assertEqual(signed, "https://signed.example.com/file?token=abc")
            mock_client.return_value.storage.from_.return_value.create_signed_url.assert_called_once_with(self.doc.storage_path, 300)

        with override_settings(SUPABASE_SIGNED_URL_EXPIRES_IN=120):
            self.assertEqual(get_signed_url_expiry(), 120)
            with patch("documents.services._get_client") as mock_client:
                mock_client.return_value.storage.from_.return_value.create_signed_url.return_value = {
                    "signedURL": "https://signed.example.com/file?token=abc"
                }
                create_signed_document_url(self.doc.storage_path)
                mock_client.return_value.storage.from_.return_value.create_signed_url.assert_called_once_with(self.doc.storage_path, 120)

    def test_invalid_signed_url_expiry_rejected(self):
        from documents.services import DocumentStorageError, get_signed_url_expiry

        for bad_value in (0, -5, "not-an-int"):
            with self.subTest(value=bad_value), override_settings(SUPABASE_SIGNED_URL_EXPIRES_IN=bad_value):
                with self.assertRaisesMessage(DocumentStorageError, "Invalid signed URL expiry"):
                    get_signed_url_expiry()

    @patch("documents.views.create_signed_document_url", return_value="https://signed.example.com/file?token=abc")
    def test_signed_url_endpoint_reports_configured_expiry(self, mock_url):
        self.client.force_login(self.owner)
        with override_settings(SUPABASE_SIGNED_URL_EXPIRES_IN=600):
            res = self.client.post(self.signed_url)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["expires_in"], 600)
        mock_url.assert_called_once_with(self.doc.storage_path, expires_in=600)

    # --- D. Frontend rendering security ---

    def test_document_detail_template_uses_safe_dom_construction(self):
        from pathlib import Path
        from django.conf import settings as django_settings

        template_text = (Path(django_settings.BASE_DIR) / "templates" / "documents" / "document_detail.html").read_text(encoding="utf-8")
        # No dynamic URL interpolation via innerHTML.
        self.assertNotIn("innerHTML", template_text)
        self.assertIn("isSafeDocumentUrl", template_text)
        self.assertIn("createElement", template_text)
        self.assertIn("link.href = data.url", template_text)
        self.assertIn("link.textContent", template_text)
        self.assertIn("rel = \"noopener noreferrer\"", template_text)


class StudentDocumentLifecyclePermissionTests(TestCase):
    """Phase 7B.9C: student document endpoints never create profiles or admit staff."""

    def setUp(self):
        self.student = User.objects.create_user(
            username="doclife@example.com", email="doclife@example.com", password="StrongPass123!"
        )
        self.staff = User.objects.create_user(
            username="docstaff@example.com", email="docstaff@example.com", password="StrongPass123!", is_staff=True
        )
        self.staff.user_permissions.set(
            Permission.objects.filter(codename__in=["view_document", "change_document"], content_type__app_label="documents")
        )

    def test_student_document_workflows_never_create_profile(self):
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("documents:student_documents")).status_code, 302)
        with patch("documents.views.upload_document_to_supabase") as mock_upload:
            res = self.client.post(reverse("documents:student_document_upload"), {"document_type": "income"})
        self.assertEqual(res.status_code, 302)
        self.assertIn(reverse("student_details"), res["Location"])
        mock_upload.assert_not_called()
        self.assertFalse(StudentProfile.objects.filter(user=self.student).exists())

    def test_staff_gets_403_on_student_document_workflows_and_no_profile(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("documents:student_documents")).status_code, 403)
        with patch("documents.views.upload_document_to_supabase") as mock_upload:
            res = self.client.post(reverse("documents:student_document_upload"), {"document_type": "income"})
        self.assertEqual(res.status_code, 403)
        mock_upload.assert_not_called()
        self.assertFalse(StudentProfile.objects.filter(user=self.staff).exists())
        # Authorized staff review tooling remains accessible.
        self.assertEqual(self.client.get(reverse("documents:admin_document_review_list")).status_code, 200)

