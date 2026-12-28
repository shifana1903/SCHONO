from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from applications.models import Application
from documents.models import Document
from documents.services import apply_document_verification
from notifications.models import Notification
from notifications.services import send_deadline_reminders, unread_notification_count
from scholarships.models import Scholarship
from students.models import StudentProfile

User = get_user_model()


class NotificationTestBase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="owner@example.com", email="owner@example.com", password="StrongPass123!"
        )
        self.other = User.objects.create_user(
            username="other@example.com", email="other@example.com", password="StrongPass123!"
        )
        self.reviewer = User.objects.create_user(
            username="reviewer@example.com",
            email="reviewer@example.com",
            password="StrongPass123!",
            is_staff=True,
            is_superuser=True,
        )
        self.profile = StudentProfile.objects.create(
            user=self.user,
            full_name="Owner Student",
            email=self.user.email,
            education_level="Undergraduate",
            course="B.E. CSE",
            department="CSE",
            current_academic_year="2nd Year",
            percentage=Decimal("80.00"),
            annual_family_income=Decimal("200000"),
            community_category="BC",
            school_background="Government",
            state="Tamil Nadu",
        )
        self.other_profile = StudentProfile.objects.create(
            user=self.other,
            full_name="Other Student",
            email=self.other.email,
            education_level="Undergraduate",
            course="B.E. CSE",
            department="CSE",
            current_academic_year="2nd Year",
            percentage=Decimal("95.00"),
            annual_family_income=Decimal("900000"),
            community_category="OC",
            school_background="Private",
            state="Tamil Nadu",
        )
        self.scholarship = Scholarship.objects.create(
            name="BC Merit Support",
            provider="State Govt",
            description="Merit scholarship",
            category="Merit",
            amount=Decimal("10000"),
            education_level="Undergraduate",
            minimum_percentage=Decimal("60"),
            maximum_annual_family_income=Decimal("500000"),
            community_eligibility="BC,MBC",
            school_background_eligibility="Government",
            eligible_states="Tamil Nadu",
            application_deadline=timezone.localdate() + timedelta(days=5),
            is_active=True,
        )

    def _make_document(self, profile=None, doc_type=Document.DocumentType.INCOME):
        return Document.objects.create(
            student_profile=profile or self.profile,
            document_type=doc_type,
            original_filename="sensitive-name.pdf",
            storage_path="tests/sensitive-name.pdf",
            verification_status=Document.VerificationStatus.PENDING,
        )


class NotificationModelTests(NotificationTestBase):
    def test_notification_creation_defaults_and_ordering(self):
        first = Notification.objects.create(
            student=self.user,
            title="First",
            message="First message",
            notification_type=Notification.Type.DOCUMENT_VERIFICATION,
        )
        second = Notification.objects.create(
            student=self.user,
            title="Second",
            message="Second message",
            notification_type=Notification.Type.APPLICATION_STATUS,
        )
        self.assertFalse(first.is_read)
        self.assertIsNone(first.read_at)
        self.assertEqual(list(Notification.objects.all()), [second, first])
        self.assertEqual(str(first).startswith(str(self.user.pk)), True)

    def test_database_indexes_and_dedupe_constraint(self):
        index_names = {index.name for index in Notification._meta.indexes}
        self.assertIn("notif_student_read_created_idx", index_names)
        self.assertIn("notif_student_type_created_idx", index_names)
        Notification.objects.create(
            student=self.user,
            title="Reminder",
            message="Deadline soon",
            notification_type=Notification.Type.DEADLINE_REMINDER,
            dedupe_key="deadline:1:2026-12-31",
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Notification.objects.create(
                    student=self.user,
                    title="Reminder",
                    message="Deadline soon",
                    notification_type=Notification.Type.DEADLINE_REMINDER,
                    dedupe_key="deadline:1:2026-12-31",
                )
        # Empty dedupe keys are not constrained (multiple status changes allowed).
        Notification.objects.create(
            student=self.user, title="A", message="A",
            notification_type=Notification.Type.DOCUMENT_VERIFICATION,
        )
        Notification.objects.create(
            student=self.user, title="B", message="B",
            notification_type=Notification.Type.DOCUMENT_VERIFICATION,
        )

    def test_destination_url_is_validated_and_scoped_to_owner(self):
        doc = self._make_document()
        note = Notification.objects.create(
            student=self.user,
            title="Doc",
            message="Approved",
            notification_type=Notification.Type.DOCUMENT_VERIFICATION,
            document=doc,
            scholarship=self.scholarship,
        )
        self.assertEqual(
            note.get_destination_url(allowed_hosts={"testserver"}),
            reverse("scholarship_detail_by_id", args=[self.scholarship.pk]),
        )
        with patch("notifications.models.reverse", return_value="https://evil.example/phish"):
            self.assertEqual(note.get_destination_url(allowed_hosts={"testserver"}), "")
        doc_note = Notification.objects.create(
            student=self.user,
            title="Doc",
            message="Approved",
            notification_type=Notification.Type.DOCUMENT_VERIFICATION,
            document=doc,
        )
        self.assertEqual(
            doc_note.get_destination_url(allowed_hosts={"testserver"}),
            reverse("documents:student_document_detail", args=[doc.pk]),
        )
        # Notification belonging to another student must not resolve the owner's document.
        doc_note.student = self.other
        self.assertEqual(doc_note.get_destination_url(allowed_hosts={"testserver"}), "")

    def test_unread_count_helper(self):
        Notification.objects.create(
            student=self.user, title="A", message="A",
            notification_type=Notification.Type.DOCUMENT_VERIFICATION,
        )
        Notification.objects.create(
            student=self.user, title="B", message="B",
            notification_type=Notification.Type.DOCUMENT_VERIFICATION,
            is_read=True, read_at=timezone.now(),
        )
        Notification.objects.create(
            student=self.other, title="C", message="C",
            notification_type=Notification.Type.DOCUMENT_VERIFICATION,
        )
        self.assertEqual(unread_notification_count(self.user), 1)
        self.assertEqual(unread_notification_count(self.other), 1)


class DocumentNotificationTests(NotificationTestBase):
    def test_approval_notifies_only_owner_without_sensitive_filename(self):
        doc = self._make_document()
        apply_document_verification(
            doc,
            status=Document.VerificationStatus.APPROVED,
            admin_remarks="",
            reviewer=self.reviewer,
        )
        notes = list(Notification.objects.all())
        self.assertEqual(len(notes), 1)
        note = notes[0]
        self.assertEqual(note.student, self.user)
        self.assertEqual(note.notification_type, Notification.Type.DOCUMENT_VERIFICATION)
        self.assertEqual(note.document, doc)
        self.assertIn("approved", note.message.lower())
        self.assertNotIn("sensitive-name.pdf", note.message)
        self.assertEqual(Notification.objects.filter(student=self.reviewer).count(), 0)

    def test_rejection_notification_includes_remarks(self):
        doc = self._make_document(doc_type=Document.DocumentType.ACADEMIC)
        apply_document_verification(
            doc,
            status=Document.VerificationStatus.REJECTED,
            admin_remarks="Document is blurred",
            reviewer=self.reviewer,
        )
        note = Notification.objects.get()
        self.assertEqual(note.notification_type, Notification.Type.DOCUMENT_VERIFICATION)
        self.assertIn("rejected", note.message.lower())
        self.assertIn("Document is blurred", note.message)
        self.assertNotIn("sensitive-name.pdf", note.message)
        self.assertEqual(note.document, doc)

    def test_unchanged_status_saves_do_not_duplicate_notifications(self):
        doc = self._make_document()
        apply_document_verification(
            doc, status=Document.VerificationStatus.APPROVED, admin_remarks="", reviewer=self.reviewer
        )
        self.assertEqual(Notification.objects.count(), 1)
        doc.save()
        apply_document_verification(
            doc, status=Document.VerificationStatus.APPROVED, admin_remarks="", reviewer=self.reviewer
        )
        doc.save(update_fields=["verification_status"])
        self.assertEqual(Notification.objects.count(), 1)

    def test_meaningful_status_change_back_to_pending_notifies_again(self):
        doc = self._make_document()
        apply_document_verification(
            doc, status=Document.VerificationStatus.APPROVED, admin_remarks="", reviewer=self.reviewer
        )
        apply_document_verification(
            doc, status=Document.VerificationStatus.PENDING, admin_remarks="", reviewer=self.reviewer
        )
        self.assertEqual(Notification.objects.count(), 2)
        self.assertEqual(
            list(Notification.objects.values_list("title", flat=True)),
            ["Certificate verification pending", "Certificate approved"],
        )

    @patch("documents.services.delete_document_from_supabase")
    def test_document_upload_view_creates_pending_notification_only_on_replacement(self, mock_delete):
        from io import BytesIO

        from django.core.files.uploadedfile import SimpleUploadedFile

        self.client.force_login(self.user)
        self.assertTrue(
            apply_document_verification(
                self._make_document(),
                status=Document.VerificationStatus.APPROVED,
                admin_remarks="",
                reviewer=self.reviewer,
            )
        )
        pdf = SimpleUploadedFile("replace.pdf", b"%PDF-1.4\n%%EOF", content_type="application/pdf")
        with patch("documents.views.upload_document_to_supabase") as mock_upload:
            mock_upload.return_value = ("tests/replaced.pdf", "application/pdf", len(pdf.read()))
            pdf.seek(0)
            res = self.client.post(
                reverse("documents:student_document_upload"),
                {"document_type": Document.DocumentType.INCOME, "document": pdf},
            )
            self.assertEqual(res.status_code, 302)
        self.assertEqual(Notification.objects.filter(title="Certificate verification pending").count(), 1)
        self.assertEqual(mock_delete.call_count, 0)  # delete is on_commit; test DB never commits

    def test_initial_pending_document_creation_does_not_notify(self):
        self._make_document()
        self.assertEqual(Notification.objects.count(), 0)


class ApplicationNotificationTests(NotificationTestBase):
    def test_status_change_notifies_owner_with_scholarship_name(self):
        app = Application.objects.create(
            student_profile=self.profile,
            scholarship=self.scholarship,
            application_status=Application.Status.NOT_APPLIED,
        )
        self.assertEqual(Notification.objects.count(), 0)
        app.application_status = Application.Status.APPLIED
        app.save()
        note = Notification.objects.get()
        self.assertEqual(note.student, self.user)
        self.assertEqual(note.notification_type, Notification.Type.APPLICATION_STATUS)
        self.assertEqual(note.application, app)
        self.assertEqual(note.scholarship, self.scholarship)
        self.assertIn("BC Merit Support", note.message)
        self.assertIn(Application.Status.APPLIED, note.message)

    def test_unchanged_application_status_does_not_notify(self):
        app = Application.objects.create(
            student_profile=self.profile,
            scholarship=self.scholarship,
            application_status=Application.Status.APPLIED,
        )
        self.assertEqual(Notification.objects.count(), 1)
        app.save()
        app.save(update_fields=["student_remarks"])
        self.assertEqual(Notification.objects.count(), 1)

    def test_application_status_notification_is_scoped_to_owner(self):
        Application.objects.create(
            student_profile=self.profile,
            scholarship=self.scholarship,
            application_status=Application.Status.UNDER_REVIEW,
        )
        self.assertEqual(Notification.objects.filter(student=self.user).count(), 1)
        self.assertEqual(Notification.objects.filter(student=self.other).count(), 0)
        self.assertEqual(Notification.objects.filter(student=self.reviewer).count(), 0)

    def test_application_track_view_status_change_creates_notification(self):
        self.client.force_login(self.user)
        app = Application.objects.create(
            student_profile=self.profile,
            scholarship=self.scholarship,
            application_status=Application.Status.APPLIED,
        )
        Notification.objects.all().delete()
        res = self.client.post(
            reverse("application_track", args=[self.scholarship.pk]),
            {"application_status": Application.Status.APPROVED},
        )
        self.assertEqual(res.status_code, 302)
        note = Notification.objects.get()
        self.assertEqual(note.application, app)
        self.assertIn(Application.Status.APPROVED, note.title)


class DeadlineReminderTests(NotificationTestBase):
    def test_only_eligible_students_with_upcoming_active_deadlines_are_notified(self):
        expired = Scholarship.objects.create(
            name="Expired Aid", provider="Govt", description="d", category="Merit",
            amount=Decimal("1000"), application_deadline=timezone.localdate() - timedelta(days=1),
            is_active=True,
        )
        inactive = Scholarship.objects.create(
            name="Inactive Aid", provider="Govt", description="d", category="Merit",
            amount=Decimal("1000"), application_deadline=timezone.localdate() + timedelta(days=2),
            is_active=False,
        )
        far_future = Scholarship.objects.create(
            name="Far Future Aid", provider="Govt", description="d", category="Merit",
            amount=Decimal("1000"), application_deadline=timezone.localdate() + timedelta(days=60),
            is_active=True,
        )
        created = send_deadline_reminders(days=7)
        self.assertEqual(created, 1)
        note = Notification.objects.get()
        self.assertEqual(note.student, self.user)
        self.assertEqual(note.notification_type, Notification.Type.DEADLINE_REMINDER)
        self.assertEqual(note.scholarship, self.scholarship)
        self.assertEqual(note.dedupe_key, f"deadline:{self.scholarship.pk}:{self.scholarship.application_deadline.isoformat()}")
        self.assertIn("BC Merit Support", note.message)
        self.assertNotIn(expired.name, note.message)
        self.assertNotIn(inactive.name, note.message)
        self.assertNotIn(far_future.name, note.message)

    def test_deadline_reminders_are_idempotent_within_period(self):
        self.assertEqual(send_deadline_reminders(days=7), 1)
        self.assertEqual(send_deadline_reminders(days=7), 0)
        self.assertEqual(send_deadline_reminders(days=7), 0)
        self.assertEqual(Notification.objects.filter(student=self.user).count(), 1)
        self.assertEqual(Notification.objects.filter(student=self.other).count(), 0)

    def test_management_command_is_idempotent_and_not_automatic(self):
        call_command("send_deadline_reminders", days=7)
        call_command("send_deadline_reminders", days=7)
        self.assertEqual(Notification.objects.count(), 1)

    def test_page_requests_do_not_create_deadline_reminders(self):
        from students.tests import _approve_required_documents

        _approve_required_documents(self.profile)
        self.client.force_login(self.user)
        self.client.get(reverse("dashboard"))
        self.client.get(reverse("notifications"))
        self.assertEqual(
            Notification.objects.filter(notification_type=Notification.Type.DEADLINE_REMINDER).count(),
            0,
        )


class NotificationViewSecurityTests(NotificationTestBase):
    def setUp(self):
        super().setUp()
        self.own_note = Notification.objects.create(
            student=self.user,
            title="Own update",
            message="Own message",
            notification_type=Notification.Type.DOCUMENT_VERIFICATION,
            document=self._make_document(),
        )
        self.other_note = Notification.objects.create(
            student=self.other,
            title="Private update",
            message="Private message",
            notification_type=Notification.Type.APPLICATION_STATUS,
        )

    def test_list_shows_only_authenticated_student_notifications_and_real_counts(self):
        self.client.force_login(self.user)
        res = self.client.get(reverse("notifications"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Own update")
        self.assertContains(res, "Own message")
        self.assertNotContains(res, "Private update")
        self.assertNotContains(res, "Private message")
        self.assertEqual(res.context["unread_count"], 1)
        self.assertContains(res, 'id="tabUnreadBadge">1<')
        self.assertContains(res, 'id="sidebarNotifCount">1<')
        self.assertContains(res, 'id="topbarNotifBadge">1<')
        self.assertContains(res, 'data-server-notifications="1"')

        list_res = self.client.get(reverse("notifications:list"))
        self.assertEqual(list_res.status_code, 200)
        self.assertContains(list_res, "Own update")
        self.assertNotContains(list_res, "Private update")

    def test_unread_and_type_filters(self):
        self.client.force_login(self.user)
        read_note = Notification.objects.create(
            student=self.user,
            title="Already read",
            message="Read body",
            notification_type=Notification.Type.APPLICATION_STATUS,
            is_read=True,
            read_at=timezone.now(),
        )
        res = self.client.get(reverse("notifications") + "?filter=unread")
        self.assertEqual([n.pk for n in res.context["notifications"]], [self.own_note.pk])
        list_section = res.content.decode("utf-8").split('id="notificationsList"')[1].split("</section>")[0]
        self.assertNotIn(read_note.title, list_section)
        type_res = self.client.get(reverse("notifications") + "?type=application_status")
        self.assertEqual([n.pk for n in type_res.context["notifications"]], [read_note.pk])
        bad_type_res = self.client.get(reverse("notifications") + "?type=invalid")
        self.assertEqual(bad_type_res.context["notification_type"], "")

    def test_mark_one_as_read_via_post(self):
        self.client.force_login(self.user)
        res = self.client.post(reverse("notifications:mark_read", args=[self.own_note.pk]))
        self.assertEqual(res.status_code, 302)
        self.own_note.refresh_from_db()
        self.assertTrue(self.own_note.is_read)
        self.assertIsNotNone(self.own_note.read_at)
        self.assertEqual(unread_notification_count(self.user), 0)
        self.assertEqual(unread_notification_count(self.other), 1)

    def test_mark_all_as_read_via_post(self):
        self.client.force_login(self.user)
        Notification.objects.create(
            student=self.user, title="Second", message="Second body",
            notification_type=Notification.Type.DEADLINE_REMINDER,
        )
        res = self.client.post(reverse("notifications:mark_all_read"))
        self.assertEqual(res.status_code, 302)
        self.assertEqual(Notification.objects.filter(student=self.user, is_read=False).count(), 0)
        self.assertEqual(Notification.objects.filter(student=self.other, is_read=False).count(), 1)
        self.assertEqual(unread_notification_count(self.user), 0)

    def test_cross_student_access_denied(self):
        self.client.force_login(self.user)
        self.assertEqual(
            self.client.post(reverse("notifications:mark_read", args=[self.other_note.pk])).status_code,
            404,
        )
        self.other_note.refresh_from_db()
        self.assertFalse(self.other_note.is_read)

    def test_unauthenticated_access_denied(self):
        for url in (
            reverse("notifications"),
            reverse("notifications:list"),
            reverse("notifications:mark_read", args=[self.own_note.pk]),
            reverse("notifications:mark_all_read"),
        ):
            res = self.client.get(url)
            self.assertEqual(res.status_code, 302)
            self.assertIn(reverse("login"), res["Location"])
            post_res = self.client.post(url)
            self.assertEqual(post_res.status_code, 302)
            self.assertIn(reverse("login"), post_res["Location"])

    def test_staff_access_is_forbidden(self):
        self.client.force_login(self.reviewer)
        for url in (reverse("notifications"), reverse("notifications:list")):
            self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.post(reverse("notifications:mark_all_read")).status_code, 403)

    def test_state_changing_endpoints_require_post(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("notifications:mark_read", args=[self.own_note.pk])).status_code, 405)
        self.assertEqual(self.client.get(reverse("notifications:mark_all_read")).status_code, 405)

    def test_csrf_enforced_on_state_changing_endpoints(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.user)
        self.assertEqual(
            csrf_client.post(reverse("notifications:mark_read", args=[self.own_note.pk])).status_code,
            403,
        )
        self.assertEqual(csrf_client.post(reverse("notifications:mark_all_read")).status_code, 403)
        self.own_note.refresh_from_db()
        self.assertFalse(self.own_note.is_read)

    def test_invalid_redirect_destination_rejected(self):
        self.client.force_login(self.user)
        res = self.client.post(
            reverse("notifications:mark_read", args=[self.own_note.pk]),
            {"next": "https://evil.example/phish"},
        )
        self.assertEqual(res.status_code, 400)
        self.own_note.refresh_from_db()
        self.assertFalse(self.own_note.is_read)
        all_res = self.client.post(
            reverse("notifications:mark_all_read"),
            {"next": "//evil.example/phish"},
        )
        self.assertEqual(all_res.status_code, 400)
        self.assertEqual(unread_notification_count(self.user), 1)

    def test_destination_links_render_for_valid_targets(self):
        self.client.force_login(self.user)
        res = self.client.get(reverse("notifications"))
        expected = reverse("documents:student_document_detail", args=[self.own_note.document_id])
        self.assertContains(res, expected)

    def test_dashboard_shows_real_notifications_and_counts(self):
        from students.tests import _approve_required_documents

        _approve_required_documents(self.profile)
        self.client.force_login(self.user)
        res = self.client.get(reverse("dashboard"))
        self.assertEqual(res.status_code, 200)
        # Three approved required documents + one direct notification.
        self.assertEqual(res.context["unread_notifications_count"], 4)
        self.assertEqual(len(res.context["recent_notifications"]), 4)
        self.assertIn(
            self.own_note.pk,
            [n.pk for n in res.context["recent_notifications"]],
        )
        self.assertContains(res, "Own update")
        self.assertContains(res, "unreadNotificationsCount: 4")
        self.assertContains(res, '<span class="sidebar-badge" id="sidebarNotifCount">4</span>')
