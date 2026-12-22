from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from documents.models import Document
from students.models import StudentProfile


def _approve_required_documents(profile):
    for doc_type in Document.required_type_values():
        Document.objects.update_or_create(
            student_profile=profile,
            document_type=doc_type,
            defaults={
                "original_filename": f"{doc_type}.pdf",
                "storage_path": f"tests/{profile.id}/{doc_type}.pdf",
                "verification_status": Document.VerificationStatus.APPROVED,
            },
        )


class StudentProfileModelTests(TestCase):
    def test_profile_completion_percent(self):
        user = User.objects.create_user(username="u1@example.com", email="u1@example.com", password="StrongPass123!")
        profile = StudentProfile.objects.create(user=user, full_name="U One", email="u1@example.com")
        # full_name + email + default state are present
        self.assertEqual(profile.profile_completion_percent, 14)

    def test_get_academic_score_prefers_percentage(self):
        user = User.objects.create_user(username="u2@example.com", email="u2@example.com", password="StrongPass123!")
        profile = StudentProfile.objects.create(user=user, full_name="U Two", email="u2@example.com", percentage=88.5, cgpa=9.1)
        self.assertEqual(profile.get_academic_score(), 88.5)


class StudentManagementViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="student@example.com", email="student@example.com", password="StrongPass123!")
        self.other = User.objects.create_user(username="other@example.com", email="other@example.com", password="StrongPass123!")

    def test_student_details_requires_login(self):
        res = self.client.get(reverse("student_details"))
        self.assertEqual(res.status_code, 302)
        self.assertIn(reverse("login"), res["Location"])

    def test_profile_requires_login(self):
        res = self.client.get(reverse("profile"))
        self.assertEqual(res.status_code, 302)

    def test_dashboard_requires_login(self):
        res = self.client.get(reverse("dashboard"))
        self.assertEqual(res.status_code, 302)

    def test_student_details_creates_and_updates_own_profile(self):
        self.client.force_login(self.user)
        from students.services import get_or_create_profile_for_user
        _approve_required_documents(get_or_create_profile_for_user(self.user))
        payload = {
            "full_name": "Student One",
            "date_of_birth": "2004-05-10",
            "gender": "Female",
            "email": "student@example.com",
            "phone_number": "9876543210",
            "address": "123 Main St",
            "district": "Coimbatore",
            "state": "Tamil Nadu",
            "pin_code": "641001",
            "college_name": "Test College",
            "college_type": "Private",
            "education_level": "Undergraduate",
            "course": "B.E. CSE",
            "department": "CSE",
            "current_academic_year": "2nd Year",
            "admission_year": "2024",
            "cgpa": "8.50",
            "percentage": "85.00",
            "previous_academic_qualification": "HSC",
            "annual_family_income": "250000",
            "parent_guardian_occupation": "Teacher",
            "income_category": "1L - 2.5L",
            "community_category": "BC",
            "school_background": "Government",
            "other_eligibility_info": "None",
        }
        res = self.client.post(reverse("student_details"), payload, follow=True)
        self.assertEqual(res.status_code, 200)
        profile = StudentProfile.objects.get(user=self.user)
        self.assertEqual(profile.full_name, "Student One")
        self.assertEqual(profile.phone_number, "9876543210")
        self.assertEqual(profile.pin_code, "641001")
        self.assertEqual(str(profile.percentage), "85.00")

        # update
        payload["course"] = "B.Tech IT"
        res2 = self.client.post(reverse("student_details"), payload, follow=True)
        self.assertEqual(res2.status_code, 200)
        profile.refresh_from_db()
        self.assertEqual(profile.course, "B.Tech IT")
        self.assertEqual(StudentProfile.objects.filter(user=self.user).count(), 1)

    def test_profile_update_is_scoped_to_owner(self):
        StudentProfile.objects.create(user=self.user, full_name="Owner", email="student@example.com")
        StudentProfile.objects.create(user=self.other, full_name="Other", email="other@example.com")
        self.client.force_login(self.user)
        res = self.client.post(reverse("profile"), {
            "full_name": "Owner Updated",
            "email": "student@example.com",
            "phone_number": "9999999999",
            "state": "Tamil Nadu",
        }, follow=True)
        self.assertEqual(res.status_code, 200)
        self.user.refresh_from_db()
        owner = StudentProfile.objects.get(user=self.user)
        other = StudentProfile.objects.get(user=self.other)
        self.assertEqual(owner.full_name, "Owner Updated")
        self.assertEqual(other.full_name, "Other")

    def test_invalid_phone_and_pin_show_validation(self):
        self.client.force_login(self.user)
        res = self.client.post(reverse("student_details"), {
            "full_name": "Bad Data",
            "email": "student@example.com",
            "phone_number": "123",
            "pin_code": "12",
            "state": "Tamil Nadu",
        })
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Enter a valid 10-digit phone number")
        self.assertContains(res, "Enter a valid 6-digit PIN code")

    def test_dashboard_shows_real_profile_data(self):
        profile = StudentProfile.objects.create(user=self.user, full_name="Dashboard User", email="student@example.com", course="BSc CS")
        _approve_required_documents(profile)
        self.client.force_login(self.user)
        res = self.client.get(reverse("dashboard"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Dashboard User")
        self.assertContains(res, "SCHONO_DASHBOARD")
