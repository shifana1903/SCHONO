from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from documents.models import Document
from students.models import StudentProfile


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

    def test_registration_rolls_back_user_when_profile_creation_fails(self):
        payload = {
            "full_name": "Rollback Student",
            "email": "rollback@example.edu",
            "mobile": "9876543210",
            "password1": "StrongPass123!",
            "password2": "StrongPass123!",
        }
        with patch("accounts.forms.StudentProfile.objects.update_or_create", side_effect=RuntimeError("profile failure")):
            with self.assertLogs("accounts.forms", level="ERROR") as logged:
                with self.assertRaises(RuntimeError):
                    self.client.post(reverse("signup"), payload)
        self.assertIn("Registration failed", logged.output[0])
        self.assertFalse(User.objects.filter(email="rollback@example.edu").exists())
        self.assertEqual(StudentProfile.objects.count(), 0)
