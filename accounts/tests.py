from unittest.mock import patch

from django.contrib.auth.models import User
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

from documents.models import Document
from students.models import StudentProfile
from students.services import create_student_profile_for_user


class AuthenticationFlowTests(TestCase):
    def test_login_page_loads(self):
        response = self.client.get(reverse("login"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Welcome Back")

    def test_signup_page_loads(self):
        response = self.client.get(reverse("signup"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Create Student Account")

    def test_user_can_register_and_profile_is_created(self):
        payload = {
            "full_name": "Test Student",
            "email": "teststudent@example.edu",
            "mobile": "9876543210",
            "password1": "StrongPass123!",
            "password2": "StrongPass123!",
        }
        response = self.client.post(reverse("signup"), payload, follow=True)
        self.assertEqual(response.status_code, 200)
        user = User.objects.get(username="teststudent@example.edu")
        self.assertEqual(user.email, "teststudent@example.edu")
        profile = StudentProfile.objects.get(user=user)
        self.assertEqual(profile.full_name, "Test Student")
        self.assertEqual(profile.phone_number, "9876543210")
        self.assertTrue(response.context["user"].is_authenticated)

    def test_duplicate_email_registration_is_rejected(self):
        User.objects.create_user(username="dupe@example.edu", email="dupe@example.edu", password="StrongPass123!")
        payload = {
            "full_name": "Another User",
            "email": "dupe@example.edu",
            "mobile": "9876543210",
            "password1": "StrongPass123!",
            "password2": "StrongPass123!",
        }
        response = self.client.post(reverse("signup"), payload)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "already exists")
        self.assertEqual(User.objects.filter(email="dupe@example.edu").count(), 1)

    def test_user_can_login_with_email(self):
        user = User.objects.create_user(username="login@example.edu", email="login@example.edu", password="StrongPass123!")
        user.first_name = "Login"
        user.save()
        response = self.client.post(
            reverse("login"),
            {"username": "login@example.edu", "password": "StrongPass123!"},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["user"].is_authenticated)

    def test_invalid_login_is_rejected(self):
        User.objects.create_user(username="badlogin@example.edu", email="badlogin@example.edu", password="StrongPass123!")
        response = self.client.post(
            reverse("login"),
            {"username": "badlogin@example.edu", "password": "wrong-password"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Invalid email or password")
        self.assertFalse(response.context["user"].is_authenticated)

    def test_logout_requires_post_and_logs_user_out(self):
        user = User.objects.create_user(username="logout@example.edu", email="logout@example.edu", password="StrongPass123!")
        self.client.force_login(user)
        get_response = self.client.get(reverse("logout"))
        self.assertEqual(get_response.status_code, 405)
        response = self.client.post(reverse("logout"), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["user"].is_authenticated)

    def test_protected_pages_redirect_when_anonymous(self):
        protected = [
            reverse("dashboard"),
            reverse("profile"),
            reverse("student_details"),
            reverse("saved_scholarships"),
            reverse("notifications"),
            reverse("application_tracking"),
            reverse("recommendations"),
        ]
        for url in protected:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertIn(reverse("login"), response["Location"], url)

    def test_protected_pages_load_for_authenticated_user(self):
        user = User.objects.create_user(username="authed@example.edu", email="authed@example.edu", password="StrongPass123!")
        profile = StudentProfile.objects.create(user=user, full_name="Authed", email="authed@example.edu")
        for doc_type in Document.required_type_values():
            Document.objects.create(
                student_profile=profile,
                document_type=doc_type,
                original_filename=f"{doc_type}.pdf",
                storage_path=f"tests/{user.id}/{doc_type}.pdf",
                verification_status=Document.VerificationStatus.APPROVED,
            )
        self.client.force_login(user)
        protected = [
            reverse("dashboard"),
            reverse("profile"),
            reverse("student_details"),
            reverse("saved_scholarships"),
            reverse("notifications"),
            reverse("application_tracking"),
            reverse("recommendations"),
        ]
        for url in protected:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, url)

    def test_password_reset_page_loads(self):
        response = self.client.get(reverse("password_reset"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Reset your password")


class LoginRedirectSecurityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="redirect@example.edu", email="redirect@example.edu", password="StrongPass123!"
        )
        StudentProfile.objects.create(user=self.user, full_name="Redirect", email="redirect@example.edu")

    def _login(self, **extra):
        return self.client.post(
            reverse("login"),
            {"username": "redirect@example.edu", "password": "StrongPass123!", **extra},
        )

    def test_valid_internal_next_redirect(self):
        target = reverse("profile")
        res = self._login(next=target)
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res["Location"], target)

    def test_external_url_rejected(self):
        for target in ("https://evil.example/steal", "http://evil.example/steal"):
            with self.subTest(target=target):
                res = self._login(next=target)
                self.assertEqual(res.status_code, 302)
                self.assertEqual(res["Location"], reverse("dashboard"))

    def test_protocol_relative_url_rejected(self):
        res = self._login(next="//evil.example/steal")
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res["Location"], reverse("dashboard"))

    def test_unsafe_scheme_rejected(self):
        for target in ("javascript:alert(1)", "data:text/html,<script>alert(1)</script>", "\\\\evil.example"):
            with self.subTest(target=target):
                res = self._login(next=target)
                self.assertEqual(res.status_code, 302)
                self.assertEqual(res["Location"], reverse("dashboard"))

    def test_default_redirect_when_next_absent_or_invalid_on_get(self):
        res = self._login()
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res["Location"], reverse("dashboard"))

        self.client.post(reverse("logout"))
        get_res = self.client.get(reverse("login") + "?next=https://evil.example/steal")
        self.assertEqual(get_res.status_code, 200)
        self.assertEqual(get_res.context["next"], "")

    def test_get_next_used_when_post_next_missing(self):
        target = reverse("student_details")
        res = self.client.post(
            reverse("login") + f"?next={target}",
            {"username": "redirect@example.edu", "password": "StrongPass123!"},
        )
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res["Location"], target)


class RegistrationHardeningTests(TestCase):
    def _payload(self, **overrides):
        return {
            "full_name": "  New Student  ",
            "email": "  New.Student@Example.EDU  ",
            "mobile": " 9876543210 ",
            "password1": "StrongPass123!",
            "password2": "StrongPass123!",
            **overrides,
        }

    def test_email_whitespace_and_case_normalization_creates_one_profile(self):
        res = self.client.post(reverse("signup"), self._payload())
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res["Location"], reverse("student_details"))
        user = User.objects.get(username="new.student@example.edu")
        self.assertEqual(user.email, "new.student@example.edu")
        self.assertEqual(user.first_name, "New")
        self.assertEqual(user.last_name, "Student")
        profile = StudentProfile.objects.get(user=user)
        self.assertEqual(profile.email, "new.student@example.edu")
        self.assertEqual(profile.full_name, "New Student")
        self.assertEqual(profile.phone_number, "9876543210")
        self.assertEqual(StudentProfile.objects.filter(user=user).count(), 1)

    def test_case_insensitive_duplicate_email_by_email_field_rejected(self):
        User.objects.create_user(username="existinguser", email="Dupe@Example.EDU", password="StrongPass123!")
        res = self.client.post(reverse("signup"), self._payload(email="  dupe@example.edu  "))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "An account with this email address already exists")
        self.assertEqual(User.objects.count(), 1)
        self.assertEqual(StudentProfile.objects.count(), 0)

    def test_case_insensitive_duplicate_email_by_username_field_rejected(self):
        User.objects.create_user(username="Dupe@Example.EDU", email="other@example.edu", password="StrongPass123!")
        res = self.client.post(reverse("signup"), self._payload(email="dupe@example.edu"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "An account with this email address already exists")
        self.assertEqual(User.objects.count(), 1)

    def test_duplicate_registration_does_not_create_another_profile(self):
        payload = self._payload()
        self.assertEqual(self.client.post(reverse("signup"), payload).status_code, 302)
        self.client.post(reverse("logout"))
        res = self.client.post(reverse("signup"), self._payload(email=" NEW.STUDENT@EXAMPLE.EDU "))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "already exists")
        self.assertEqual(User.objects.filter(username="new.student@example.edu").count(), 1)
        self.assertEqual(StudentProfile.objects.count(), 1)

    def test_concurrent_duplicate_registration_race_is_handled_atomically(self):
        """Simulate a unique-constraint race on profile creation; no orphan User remains."""
        with patch(
            "accounts.services.StudentProfile.objects.create",
            side_effect=IntegrityError("UNIQUE constraint failed: students_studentprofile.user_id"),
        ):
            res = self.client.post(reverse("signup"), self._payload())
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "An account with this email address already exists")
        self.assertEqual(User.objects.count(), 0)
        self.assertEqual(StudentProfile.objects.count(), 0)


class EmailSynchronizationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="email@example.edu", email="email@example.edu", password="StrongPass123!"
        )
        self.profile = StudentProfile.objects.create(
            user=self.user, full_name="Email User", email="email@example.edu"
        )

    def test_user_email_update_synchronizes_profile_without_profile_save(self):
        with patch.object(StudentProfile, "save", side_effect=AssertionError("profile.save should not run")):
            self.user.email = "  Updated@Example.EDU "
            self.user.save()
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.email, "updated@example.edu")

    def test_empty_user_email_does_not_overwrite_valid_profile_email(self):
        self.user.email = ""
        self.user.save()
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.email, "email@example.edu")

    def test_profile_save_cannot_diverge_from_user_email(self):
        self.profile.email = "tampered@example.edu"
        self.profile.save()
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.email, "email@example.edu")

    def test_repeated_get_requests_do_not_write_profile(self):
        self.client.force_login(self.user)
        with patch.object(StudentProfile, "save", side_effect=AssertionError("unexpected profile.save on GET")):
            for _ in range(3):
                self.assertEqual(self.client.get(reverse("student_details")).status_code, 200)
                self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.email, "email@example.edu")

    def test_profile_form_rejects_mismatched_email_and_accepts_blank_default(self):
        self.client.force_login(self.user)
        base = {
            "full_name": "Email User",
            "email": "different@example.edu",
            "phone_number": "9876543210",
        }
        res = self.client.post(reverse("profile"), base)
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "account email is authoritative")
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.email, "email@example.edu")

        res = self.client.post(reverse("profile"), {**base, "email": ""})
        self.assertEqual(res.status_code, 302)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.email, "email@example.edu")


class ProfileLifecycleAndRoleTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="lifecycle@example.edu", email="lifecycle@example.edu", password="StrongPass123!"
        )
        self.staff = User.objects.create_user(
            username="staff@example.edu", email="staff@example.edu", password="StrongPass123!", is_staff=True
        )
        self.superuser = User.objects.create_superuser(
            username="admin@example.edu", email="admin@example.edu", password="StrongPass123!"
        )
        self.profile = StudentProfile.objects.create(
            user=self.user, full_name="Lifecycle", email="lifecycle@example.edu", course="B.E. CSE"
        )

    def test_existing_profile_retrieved_without_duplication(self):
        self.client.force_login(self.user)
        for url in (reverse("student_details"), reverse("profile"), reverse("dashboard")):
            self.client.get(url)
        self.assertEqual(StudentProfile.objects.filter(user=self.user).count(), 1)

    def test_missing_profile_not_created_on_student_gets(self):
        no_profile_user = User.objects.create_user(
            username="noprofile@example.edu", email="noprofile@example.edu", password="StrongPass123!"
        )
        self.client.force_login(no_profile_user)
        self.assertEqual(self.client.get(reverse("student_details")).status_code, 200)
        for url in (reverse("profile"), reverse("dashboard"), reverse("documents:student_documents"), reverse("application_tracking")):
            res = self.client.get(url)
            self.assertEqual(res.status_code, 302, url)
            self.assertIn(reverse("student_details"), res["Location"], url)
        self.assertFalse(StudentProfile.objects.filter(user=no_profile_user).exists())

    def test_explicit_profile_completion_on_valid_post(self):
        no_profile_user = User.objects.create_user(
            username="complete@example.edu", email="complete@example.edu", password="StrongPass123!"
        )
        self.client.force_login(no_profile_user)
        res = self.client.post(reverse("student_details"), {
            "full_name": "Complete Me",
            "email": "complete@example.edu",
            "phone_number": "9876543210",
        })
        self.assertEqual(res.status_code, 302)
        profile = StudentProfile.objects.get(user=no_profile_user)
        self.assertEqual(profile.full_name, "Complete Me")
        self.assertEqual(profile.email, "complete@example.edu")

    def test_staff_and_superusers_get_no_student_profile(self):
        from scholarships.models import Scholarship

        sch = Scholarship.objects.create(
            name="Test Aid", provider="Govt", description="d", category="Merit", amount=1000,
        )
        for account in (self.staff, self.superuser):
            with self.subTest(account=account.username):
                self.client.force_login(account)
                for url in (
                    reverse("student_details"), reverse("profile"), reverse("dashboard"),
                    reverse("documents:student_documents"), reverse("application_tracking"),
                ):
                    res = self.client.get(url)
                    self.assertEqual(res.status_code, 403, (account.username, url))
                self.assertEqual(self.client.get(reverse("scholarship_detail_by_id", args=[sch.pk])).status_code, 200)
                self.assertEqual(self.client.get(reverse("notifications")).status_code, 403)
                self.assertFalse(StudentProfile.objects.filter(user=account).exists())

    def test_staff_cannot_use_student_document_upload_or_application_tracking(self):
        from unittest.mock import patch

        for account in (self.staff, self.superuser):
            with self.subTest(account=account.username):
                self.client.force_login(account)
                with patch("documents.views.upload_document_to_supabase") as mock_upload:
                    res = self.client.post(reverse("documents:student_document_upload"), {"document_type": "income"})
                self.assertEqual(res.status_code, 403)
                mock_upload.assert_not_called()
                res = self.client.post(reverse("application_track", args=[1]))
                self.assertEqual(res.status_code, 403)
                self.assertFalse(StudentProfile.objects.filter(user=account).exists())

    def test_concurrent_profile_creation_returns_existing_row(self):
        with patch(
            "students.services.StudentProfile.objects.create",
            side_effect=IntegrityError("UNIQUE constraint failed: students_studentprofile.user_id"),
        ):
            profile, created = create_student_profile_for_user(self.user, full_name="Race", email=self.user.email)
        self.assertFalse(created)
        self.assertEqual(profile.pk, self.profile.pk)
        self.assertEqual(profile.course, "B.E. CSE")

    def test_create_student_profile_rejects_staff_and_superusers(self):
        for account in (self.staff, self.superuser):
            with self.subTest(account=account.username):
                with self.assertRaises(ValueError):
                    create_student_profile_for_user(account)
        self.assertEqual(StudentProfile.objects.count(), 1)

    def test_existing_profile_data_preserved_on_get(self):
        self.client.force_login(self.user)
        for _ in range(2):
            self.client.get(reverse("student_details"))
            self.client.get(reverse("profile"))
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.full_name, "Lifecycle")
        self.assertEqual(self.profile.course, "B.E. CSE")
        self.assertEqual(self.profile.email, "lifecycle@example.edu")
