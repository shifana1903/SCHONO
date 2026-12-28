import re
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from documents.models import Document
from scholarships.models import Scholarship
from scholarships.services import check_eligibility
from students.forms import ACADEMIC_YEAR_NUMBERS, SUPPORTED_ACADEMIC_YEARS, SUPPORTED_EDUCATION_LEVELS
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
        profile = StudentProfile.objects.create(
            user=self.user, full_name="Student One", email="student@example.com"
        )
        _approve_required_documents(profile)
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


def _valid_payload(**overrides):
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
        "other_eligibility_info": "First graduate status",
    }
    payload.update(overrides)
    return payload


def _selected_option(html, select_id, value):
    """True when the option with the given value is marked selected in the given select."""
    select_match = re.search(
        r'<select[^>]*\bid="' + re.escape(select_id) + r'"[^>]*>(.*?)</select>',
        html,
        re.DOTALL,
    )
    if not select_match:
        return False
    option = re.search(
        r'<option\s+value="' + re.escape(value) + r'"([^>]*)>',
        select_match.group(1),
    )
    return bool(option and re.search(r"\bselected\b", option.group(1)))


class StudentProfileFormUIIntegrationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="student@example.com", email="student@example.com", password="StrongPass123!")
        self.other = User.objects.create_user(username="other@example.com", email="other@example.com", password="StrongPass123!")
        self.client.force_login(self.user)

    def test_every_canonical_income_category_submits_successfully(self):
        profile = StudentProfile.objects.create(user=self.user, full_name="Income User", email="student@example.com")
        _approve_required_documents(profile)
        for value, _label in StudentProfile.INCOME_CATEGORY_CHOICES:
            with self.subTest(view="student_details", income_category=value):
                res = self.client.post(reverse("student_details"), _valid_payload(income_category=value))
                self.assertEqual(res.status_code, 302)
                profile.refresh_from_db()
                self.assertEqual(profile.income_category, value)
            with self.subTest(view="profile", income_category=value):
                res = self.client.post(reverse("profile"), _valid_payload(income_category=value))
                self.assertEqual(res.status_code, 302)
                profile.refresh_from_db()
                self.assertEqual(profile.income_category, value)

    def test_invalid_income_category_values_are_rejected(self):
        profile = StudentProfile.objects.create(
            user=self.user,
            full_name="Income User",
            email="student@example.com",
            income_category="2.5L - 5L",
        )
        for invalid in ("Below ₹1,00,000", "Below ₹2,50,000 (EWS/Priority)", "₹2,50,001 – ₹5,00,000", "TAMPERED"):
            for url_name in ("student_details", "profile"):
                with self.subTest(view=url_name, value=invalid):
                    res = self.client.post(reverse(url_name), _valid_payload(income_category=invalid))
                    self.assertEqual(res.status_code, 200)
                    self.assertContains(res, "Select a valid")
                    profile.refresh_from_db()
                    self.assertEqual(profile.income_category, "2.5L - 5L")

    def test_existing_income_category_renders_as_selected(self):
        for value, _label in StudentProfile.INCOME_CATEGORY_CHOICES:
            StudentProfile.objects.update_or_create(
                user=self.user,
                defaults={"full_name": "Income User", "email": "student@example.com", "income_category": value},
            )
            for url_name, select_id in (("profile", "pfIncomeCategory"), ("student_details", "sdIncomeCategory")):
                with self.subTest(view=url_name, value=value):
                    res = self.client.get(reverse(url_name))
                    self.assertEqual(res.status_code, 200)
                    self.assertTrue(_selected_option(res.content.decode(), select_id, value))

    def test_existing_community_values_render_correctly(self):
        communities = ["OC", "BC", "MBC", "DNC", "SC", "ST", "SCC", "Prefer not to say"]
        for community in communities:
            StudentProfile.objects.update_or_create(
                user=self.user,
                defaults={"full_name": "Community User", "email": "student@example.com", "community_category": community},
            )
            for url_name, select_id in (("profile", "pfCommunity"), ("student_details", "sdCommunity")):
                with self.subTest(view=url_name, community=community):
                    res = self.client.get(reverse(url_name))
                    self.assertEqual(res.status_code, 200)
                    html = res.content.decode()
                    self.assertTrue(_selected_option(html, select_id, community))
                    self.assertNotIn('value="MBC / DNC"', html)

    def test_blank_community_selection_is_handled_safely(self):
        profile = StudentProfile.objects.create(
            user=self.user,
            full_name="Blank Community",
            email="student@example.com",
            community_category="BC",
        )
        for url_name in ("student_details", "profile"):
            with self.subTest(view=url_name):
                res = self.client.post(reverse(url_name), _valid_payload(community_category=""))
                self.assertEqual(res.status_code, 302)
                profile.refresh_from_db()
                self.assertEqual(profile.community_category, "")
                get_res = self.client.get(reverse(url_name))
                self.assertTrue(_selected_option(get_res.content.decode(), "sdCommunity" if url_name == "student_details" else "pfCommunity", ""))

    def test_profile_form_post_reaches_django_view_and_saves_changes(self):
        profile = StudentProfile.objects.create(user=self.user, full_name="Original", email="student@example.com")
        res = self.client.post(reverse("profile"), _valid_payload(full_name="Updated Name", course="B.Tech EEE"), follow=True)
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Profile updated successfully.")
        profile.refresh_from_db()
        self.assertEqual(profile.full_name, "Updated Name")
        self.assertEqual(profile.course, "B.Tech EEE")
        self.assertEqual(profile.income_category, "1L - 2.5L")

    def test_saved_values_persist_after_fresh_get(self):
        self.client.post(reverse("student_details"), _valid_payload(
            full_name="Persisted Student",
            income_category="5L - 8L",
            community_category="DNC",
            annual_family_income="610000",
        ))
        profile = StudentProfile.objects.get(user=self.user)
        self.assertEqual(profile.income_category, "5L - 8L")
        self.assertEqual(profile.community_category, "DNC")
        for url_name, income_id, community_id in (
            ("profile", "pfIncomeCategory", "pfCommunity"),
            ("student_details", "sdIncomeCategory", "sdCommunity"),
        ):
            with self.subTest(view=url_name):
                html = self.client.get(reverse(url_name)).content.decode()
                self.assertIn('value="Persisted Student"', html)
                self.assertIn('value="610000.00"', html)
                self.assertTrue(_selected_option(html, income_id, "5L - 8L"))
                self.assertTrue(_selected_option(html, community_id, "DNC"))

    def test_profile_ownership_cannot_be_changed_through_post(self):
        own = StudentProfile.objects.create(user=self.user, full_name="Owner", email="student@example.com")
        StudentProfile.objects.create(user=self.other, full_name="Other", email="other@example.com")
        for url_name in ("student_details", "profile"):
            with self.subTest(view=url_name):
                res = self.client.post(reverse(url_name), _valid_payload(user=str(self.other.pk)))
                self.assertEqual(res.status_code, 302)
                own.refresh_from_db()
                self.assertEqual(own.user, self.user)
                self.assertEqual(StudentProfile.objects.get(user=self.other).full_name, "Other")

    def test_disability_info_does_not_accumulate_duplicates(self):
        profile = StudentProfile.objects.create(user=self.user, full_name="Disability User", email="student@example.com")
        for _ in range(3):
            res = self.client.post(reverse("student_details"), _valid_payload(
                disability_info="Yes",
                other_eligibility_info="First graduate status",
            ))
            self.assertEqual(res.status_code, 302)
        profile.refresh_from_db()
        self.assertEqual(profile.other_eligibility_info, "First graduate status\nDisability/Special category: Yes")
        html = self.client.get(reverse("student_details")).content.decode()
        self.assertTrue(_selected_option(html, "sdDisability", "Yes"))
        self.assertIn("First graduate status", html)
        self.assertNotIn("Disability/Special category: Yes</textarea>", html)

        res = self.client.post(reverse("student_details"), _valid_payload(
            disability_info="No",
            other_eligibility_info="First graduate status\nDisability/Special category: Yes",
        ))
        self.assertEqual(res.status_code, 302)
        profile.refresh_from_db()
        self.assertEqual(profile.other_eligibility_info, "First graduate status")
        html = self.client.get(reverse("student_details")).content.decode()
        self.assertTrue(_selected_option(html, "sdDisability", "No"))

    def test_profile_post_preserves_stored_disability_and_unrelated_info(self):
        stored_info = "Sports achievement\nDisability/Special category: Yes"
        profile = StudentProfile.objects.create(
            user=self.user,
            full_name="Preserve User",
            email="student@example.com",
            other_eligibility_info=stored_info,
        )
        # profile.html has no disability dropdown; it submits the stored notes verbatim.
        res = self.client.post(reverse("profile"), _valid_payload(other_eligibility_info=stored_info))
        self.assertEqual(res.status_code, 302)
        profile.refresh_from_db()
        self.assertEqual(profile.other_eligibility_info, stored_info)

    def test_real_document_statuses_appear_on_profile_page(self):
        profile = StudentProfile.objects.create(user=self.user, full_name="Docs User", email="student@example.com")
        Document.objects.create(
            student_profile=profile, document_type="income", original_filename="income.pdf",
            storage_path="tests/income.pdf", verification_status=Document.VerificationStatus.APPROVED,
        )
        Document.objects.create(
            student_profile=profile, document_type="community", original_filename="community.pdf",
            storage_path="tests/community.pdf", verification_status=Document.VerificationStatus.REJECTED,
            admin_remarks="Document is illegible",
        )
        Document.objects.create(
            student_profile=profile, document_type="academic", original_filename="academic.pdf",
            storage_path="tests/academic.pdf", verification_status=Document.VerificationStatus.PENDING,
        )
        res = self.client.get(reverse("profile"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "1/3 Docs Verified")
        self.assertContains(res, "Income Certificate")
        self.assertContains(res, "Community Certificate")
        self.assertContains(res, "Academic Certificate")
        self.assertContains(res, "Other Supporting Document")
        self.assertContains(res, "income.pdf")
        self.assertContains(res, "Pending Review")
        self.assertContains(res, "Not Uploaded")
        self.assertNotContains(res, "Docs Verified (Demo)")
        self.assertNotContains(res, "simulated frontend checks")

    def test_missing_document_records_are_handled_safely(self):
        StudentProfile.objects.create(user=self.user, full_name="No Docs", email="student@example.com")
        res = self.client.get(reverse("profile"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "0/3 Docs Verified")
        self.assertContains(res, "Not Uploaded")
        self.assertNotContains(res, "Docs Verified (Demo)")

    def test_rejected_documents_display_remarks_only_when_rejected(self):
        profile = StudentProfile.objects.create(user=self.user, full_name="Remarks User", email="student@example.com")
        Document.objects.create(
            student_profile=profile, document_type="income", original_filename="income.pdf",
            storage_path="tests/income.pdf", verification_status=Document.VerificationStatus.APPROVED,
            admin_remarks="Approved note should stay hidden",
        )
        Document.objects.create(
            student_profile=profile, document_type="community", original_filename="community.pdf",
            storage_path="tests/community.pdf", verification_status=Document.VerificationStatus.REJECTED,
            admin_remarks="Rejected: blurry scan",
        )
        res = self.client.get(reverse("profile"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Rejected: blurry scan")
        self.assertNotContains(res, "Approved note should stay hidden")
        self.assertNotContains(res, "storage_path")

    def test_javascript_does_not_prevent_legitimate_profile_submission(self):
        js_dir = Path(settings.BASE_DIR) / "static" / "js"
        dashboard_js = (js_dir / "dashboard.js").read_text(encoding="utf-8")
        details_js = (js_dir / "student_details.js").read_text(encoding="utf-8")
        profile_html = (Path(settings.BASE_DIR) / "templates" / "profile.html").read_text(encoding="utf-8")

        self.assertNotIn("preventDefault", dashboard_js)
        self.assertNotIn("saveProfile", dashboard_js)
        self.assertNotIn("saveProfile", details_js)
        self.assertIn('action="{% url \'profile\' %}"', profile_html)
        self.assertIn("{% csrf_token %}", profile_html)
        self.assertNotIn("preventDefault", profile_html)

    def test_profile_fields_are_not_overwritten_by_demo_localstorage_data(self):
        js_dir = Path(settings.BASE_DIR) / "static" / "js"
        dashboard_js = (js_dir / "dashboard.js").read_text(encoding="utf-8")
        details_js = (js_dir / "student_details.js").read_text(encoding="utf-8")
        profile_html = (Path(settings.BASE_DIR) / "templates" / "profile.html").read_text(encoding="utf-8")
        details_html = (Path(settings.BASE_DIR) / "templates" / "student_details.html").read_text(encoding="utf-8")

        for snippet in ("getProfile", "fillFields", "renderDocs", "Docs Verified (Demo)"):
            self.assertNotIn(snippet, dashboard_js)
        for snippet in ("getProfile", "populateForm", "collectProfileFromForm"):
            self.assertNotIn(snippet, details_js)
        for snippet in ("localStorage demo", "Docs Verified (Demo)", "simulated frontend checks"):
            self.assertNotIn(snippet, profile_html)
        self.assertNotIn("Saved automatically in demo mode", details_html)

        profile = StudentProfile.objects.create(
            user=self.user,
            full_name="Authoritative Name",
            email="student@example.com",
            income_category="Above 8L",
            community_category="SC",
            course="B.Sc Mathematics",
        )
        html = self.client.get(reverse("profile")).content.decode()
        self.assertIn("Authoritative Name", html)
        self.assertIn("B.Sc Mathematics", html)
        self.assertTrue(_selected_option(html, "pfIncomeCategory", "Above 8L"))
        self.assertTrue(_selected_option(html, "pfCommunity", "SC"))
        self.assertEqual(profile.income_category, "Above 8L")


class AcademicAndFinancialValidationTests(TestCase):
    """Phase 7B.9B: academic, financial and eligibility-alignment validation."""

    def setUp(self):
        self.user = User.objects.create_user(username="valid@example.com", email="valid@example.com", password="StrongPass123!")
        self.client.force_login(self.user)
        # GET must not create a profile as a side effect.
        self.client.get(reverse("student_details"))
        self.assertFalse(StudentProfile.objects.filter(user=self.user).exists())

    def _post(self, **overrides):
        overrides.setdefault("email", self.user.email)
        payload = _valid_payload(**overrides)
        return self.client.post(reverse("student_details"), payload)

    def _snapshot(self):
        # Compare field values/defaults only; no blank profile is created on GET.
        profile = StudentProfile.objects.filter(user=self.user).first()
        return {
            field.name: getattr(profile, field.name) if profile else field.get_default()
            for field in StudentProfile._meta.fields
            if field.name not in ("id", "user", "created_at", "updated_at")
        }

    def _post_invalid(self, expected_text, **overrides):
        before = self._snapshot()
        res = self._post(**overrides)
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, expected_text)
        # Invalid submissions must not persist any submitted field values.
        self.assertEqual(self._snapshot(), before)
        return res

    def test_date_of_birth_rejects_future_and_malformed_dates(self):
        today = timezone.localdate()
        self._post_invalid("Date of birth cannot be in the future", date_of_birth=(today + timedelta(days=1)).isoformat())

        for malformed in ("not-a-date", "2004-13-45", "2004/05/10"):
            with self.subTest(value=malformed):
                res = self._post(date_of_birth=malformed)
                self.assertEqual(res.status_code, 200)
                self.assertFalse(StudentProfile.objects.filter(user=self.user).exists())

        self.assertEqual(self._post(date_of_birth=today.isoformat()).status_code, 302)
        self.assertEqual(StudentProfile.objects.get(user=self.user).date_of_birth, today)

        self.assertEqual(self._post(date_of_birth="").status_code, 302)
        self.assertIsNone(StudentProfile.objects.get(user=self.user).date_of_birth)

        # No arbitrary age restriction: an adult born decades ago is accepted.
        self.assertEqual(self._post(date_of_birth="1950-01-01").status_code, 302)

    def test_supported_education_levels_are_accepted_and_render_selected(self):
        for level in SUPPORTED_EDUCATION_LEVELS:
            with self.subTest(level=level):
                res = self._post(education_level=level)
                self.assertEqual(res.status_code, 302)
                profile = StudentProfile.objects.get(user=self.user)
                self.assertEqual(profile.education_level, level)
                for url_name, select_id in (("student_details", "sdEducationLevel"), ("profile", "pfEducationLevel")):
                    html = self.client.get(reverse(url_name)).content.decode()
                    self.assertTrue(_selected_option(html, select_id, level))

    def test_invalid_education_level_is_rejected_and_blank_is_allowed(self):
        for invalid in ("Diploma / ITI", "Any", "Bachelor of Everything"):
            with self.subTest(value=invalid):
                self._post_invalid("Select a valid education level", education_level=invalid)
        self.assertEqual(self._post(education_level="").status_code, 302)

    def test_iti_and_diploma_are_distinct_in_templates_and_form(self):
        StudentProfile.objects.create(user=self.user, full_name="Valid", email=self.user.email)
        for url_name in ("student_details", "profile"):
            html = self.client.get(reverse(url_name)).content.decode()
            self.assertIn('value="ITI"', html)
            self.assertIn('value="Diploma"', html)
            self.assertNotIn('value="Diploma / ITI"', html)

    def test_academic_year_choices_validated_and_rendered(self):
        current_year = timezone.localdate().year
        for year in SUPPORTED_ACADEMIC_YEARS:
            with self.subTest(year=year):
                # Keep admission year consistent for numbered years.
                admission = current_year - (ACADEMIC_YEAR_NUMBERS.get(year, 1) - 1)
                res = self._post(current_academic_year=year, admission_year=str(admission))
                self.assertEqual(res.status_code, 302)
                profile = StudentProfile.objects.get(user=self.user)
                self.assertEqual(profile.current_academic_year, year)
                for url_name, select_id in (("student_details", "sdAcademicYear"), ("profile", "pfAcademicYear")):
                    html = self.client.get(reverse(url_name)).content.decode()
                    self.assertTrue(_selected_option(html, select_id, year))
        for invalid in ("5th Year", "10th", "Final Year (4th)"):
            with self.subTest(invalid=invalid):
                self._post_invalid("Select a valid current academic year", current_academic_year=invalid)
        self.assertEqual(self._post(current_academic_year="").status_code, 302)

    def test_admission_year_and_academic_year_consistency(self):
        current_year = timezone.localdate().year
        self._post_invalid(
            "Current academic year is inconsistent with the admission year",
            admission_year=str(current_year),
            current_academic_year="4th Year",
        )
        self._post_invalid(
            "Admission year cannot be in the future",
            admission_year=str(current_year + 1),
            current_academic_year="1st Year",
        )

        # Consistent 4th year (admitted three years ago) and longer-than-minimum gap are accepted.
        for admission in (current_year - 3, current_year - 6):
            with self.subTest(admission=admission):
                self.assertEqual(self._post(admission_year=str(admission), current_academic_year="4th Year").status_code, 302)

        # Final Year has no known year number: no duration assumption is applied.
        self.assertEqual(self._post(admission_year=str(current_year - 1), current_academic_year="Final Year").status_code, 302)
        self.assertEqual(self._post(admission_year=str(current_year - 6), current_academic_year="Final Year").status_code, 302)

    def test_academic_score_ranges_and_optional_values(self):
        expected_decimals = {
            "0": "0.00", "100": "100.00", "85.50": "85.50",
            "10": "10.00", "8.50": "8.50",
        }
        for field, valid, invalid in (
            ("percentage", ("0", "100", "85.50"), ("-0.01", "100.01", "abc")),
            ("cgpa", ("0", "10", "8.50"), ("-0.01", "10.01", "abc")),
        ):
            for value in valid:
                with self.subTest(field=field, value=value, expected="valid"):
                    self.assertEqual(self._post(**{field: value}).status_code, 302)
                    profile = StudentProfile.objects.get(user=self.user)
                    self.assertEqual(str(getattr(profile, field)), expected_decimals[value])
            for value in invalid:
                with self.subTest(field=field, value=value, expected="invalid"):
                    res = self._post(**{field: value})
                    self.assertEqual(res.status_code, 200)
                    self.assertEqual(str(getattr(StudentProfile.objects.get(user=self.user), field)), expected_decimals[valid[-1]])

        # Empty optional scores are allowed; differing percentage and CGPA are not rejected.
        self.assertEqual(self._post(percentage="", cgpa="").status_code, 302)
        profile = StudentProfile.objects.get(user=self.user)
        self.assertIsNone(profile.percentage)
        self.assertIsNone(profile.cgpa)
        self.assertEqual(self._post(percentage="78.00", cgpa="9.20").status_code, 302)

    def test_financial_validation_and_no_category_income_derivation(self):
        expected_income = {
            "0": "0.00", "250000": "250000.00", "1500000.50": "1500000.50",
        }
        for valid in expected_income:
            with self.subTest(income=valid):
                self.assertEqual(self._post(annual_family_income=valid).status_code, 302)
                self.assertEqual(str(StudentProfile.objects.get(user=self.user).annual_family_income), expected_income[valid])
        self.assertEqual(self._post(annual_family_income="250000").status_code, 302)
        for invalid in ("-1", "not-a-number", "1234567890123"):
            with self.subTest(income=invalid):
                res = self._post(annual_family_income=invalid)
                self.assertEqual(res.status_code, 200)
                self.assertEqual(str(StudentProfile.objects.get(user=self.user).annual_family_income), "250000.00")

        # Income category never derives or overrides the authoritative numeric income.
        payload = _valid_payload(annual_family_income="", income_category="Above 8L", email=self.user.email)
        self.assertEqual(self.client.post(reverse("profile"), payload).status_code, 302)
        profile = StudentProfile.objects.get(user=self.user)
        self.assertIsNone(profile.annual_family_income)
        self.assertEqual(profile.income_category, "Above 8L")

    def test_form_saved_values_match_eligibility_engine(self):
        current_year = timezone.localdate().year
        res = self._post(
            education_level="ITI",
            current_academic_year="Final Year",
            admission_year=str(current_year - 2),
            community_category="DNC",
            annual_family_income="180000",
            income_category="1L - 2.5L",
            percentage="72.00",
        )
        self.assertEqual(res.status_code, 302)
        profile = StudentProfile.objects.get(user=self.user)

        iti_dnc_sch = Scholarship.objects.create(
            name="ITI DNC Aid", provider="Govt", description="d", category="Need", amount=Decimal("5000"),
            education_level=Scholarship.EducationLevel.ITI, community_eligibility="DNC",
            eligible_academic_years="Final Year", minimum_percentage=Decimal("60"),
            maximum_annual_family_income=Decimal("250000"), is_active=True,
        )
        status, reasons = check_eligibility(profile, iti_dnc_sch)
        self.assertEqual(status, "Eligible")
        self.assertTrue(all(set(r) == {"ok", "message"} for r in reasons))

        diploma_only_sch = Scholarship.objects.create(
            name="Diploma Only", provider="Govt", description="d", category="Need", amount=Decimal("5000"),
            education_level=Scholarship.EducationLevel.DIPLOMA, is_active=True,
        )
        self.assertEqual(check_eligibility(profile, diploma_only_sch)[0], "Not Eligible")

        mbc_sch = Scholarship.objects.create(
            name="MBC Only", provider="Govt", description="d", category="Need", amount=Decimal("5000"),
            community_eligibility="MBC", is_active=True,
        )
        self.assertEqual(check_eligibility(profile, mbc_sch)[0], "Not Eligible")

        low_income_limit_sch = Scholarship.objects.create(
            name="Low Income Cap", provider="Govt", description="d", category="Need", amount=Decimal("5000"),
            maximum_annual_family_income=Decimal("100000"), is_active=True,
        )
        self.assertEqual(check_eligibility(profile, low_income_limit_sch)[0], "Not Eligible")


class DashboardDataIntegrityTests(TestCase):
    """Phase 7B.9D: dashboard statistics and content come from real Django models."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="dash@example.com", email="dash@example.com", password="StrongPass123!"
        )
        self.profile = StudentProfile.objects.create(
            user=self.user,
            full_name="Dash Student",
            email="dash@example.com",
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
        _approve_required_documents(self.profile)
        # Clear notification rows produced by required-document approvals so each
        # dashboard test starts from a known zero-notification baseline.
        from notifications.models import Notification
        Notification.objects.filter(student=self.user).delete()
        self.client.force_login(self.user)

        today = timezone.localdate()
        self.eligible_sch = Scholarship.objects.create(
            name="Eligible Future Aid", provider="Govt", description="d", category="Merit", amount=Decimal("10000"),
            education_level="Undergraduate", minimum_percentage=Decimal("60"),
            maximum_annual_family_income=Decimal("500000"), community_eligibility="BC,MBC",
            school_background_eligibility="Government", eligible_states="Tamil Nadu",
            application_deadline=today + timedelta(days=10), is_active=True,
        )
        self.ineligible_sch = Scholarship.objects.create(
            name="High Score Aid", provider="Govt", description="d", category="Merit", amount=Decimal("10000"),
            minimum_percentage=Decimal("95"), application_deadline=today + timedelta(days=20), is_active=True,
        )
        self.expired_sch = Scholarship.objects.create(
            name="Expired Aid", provider="Govt", description="d", category="Merit", amount=Decimal("10000"),
            application_deadline=today - timedelta(days=1), is_active=True,
        )
        self.inactive_sch = Scholarship.objects.create(
            name="Inactive Aid", provider="Govt", description="d", category="Merit", amount=Decimal("10000"),
            application_deadline=today + timedelta(days=30), is_active=False,
        )

    def _dashboard(self):
        res = self.client.get(reverse("dashboard"))
        self.assertEqual(res.status_code, 200)
        return res

    def test_statistics_match_database_records(self):
        from applications.models import Application
        from saved_scholarships.models import SavedScholarship

        SavedScholarship.objects.create(student=self.user, scholarship=self.eligible_sch)
        SavedScholarship.objects.create(student=self.user, scholarship=self.ineligible_sch)
        for index, status in enumerate((
            Application.Status.APPLIED,
            Application.Status.UNDER_REVIEW,
            Application.Status.APPROVED,
            Application.Status.REJECTED,
            Application.Status.NOT_APPLIED,
        )):
            sch = Scholarship.objects.create(
                name=f"Tracked Aid {index}", provider="Govt", description="d", category="Merit",
                amount=Decimal("1000"), is_active=False,
            )
            Application.objects.create(student_profile=self.profile, scholarship=sch, application_status=status)
        Document.objects.create(
            student_profile=self.profile, document_type=Document.DocumentType.OTHER,
            original_filename="pending.pdf", storage_path="tests/pending.pdf",
            verification_status=Document.VerificationStatus.PENDING,
        )
        res = self._dashboard()
        ctx = res.context
        self.assertEqual(ctx["scholarship_count"], 3)
        self.assertEqual(ctx["eligible_count"], 1)
        self.assertEqual(ctx["upcoming_deadline_count"], 2)
        self.assertEqual(ctx["saved_count"], 2)
        self.assertEqual(ctx["submitted_count"], 4)
        self.assertEqual(ctx["application_count"], 4)
        self.assertEqual(ctx["pending_count"], 2)
        self.assertEqual(ctx["approved_count"], 1)
        self.assertEqual(ctx["rejected_count"], 1)
        self.assertEqual(ctx["required_docs_count"], 3)
        self.assertEqual(ctx["approved_docs_count"], 3)
        self.assertEqual(ctx["pending_docs_count"], 1)
        self.assertEqual(ctx["rejected_docs_count"], 0)
        # Four application status changes generate four real notifications.
        self.assertEqual(ctx["unread_notifications_count"], 4)
        self.assertTrue(ctx["notifications_available"])
        self.assertEqual(len(ctx["recent_notifications"]), 4)
        self.assertContains(res, "upcomingDeadlineCount: 2")
        self.assertContains(res, "pendingAppsCount: 2")
        self.assertContains(res, "unreadNotificationsCount: 4")

    def test_rejected_document_count_is_separate_from_pending(self):
        Document.objects.create(
            student_profile=self.profile, document_type=Document.DocumentType.OTHER,
            original_filename="rejected.pdf", storage_path="tests/rejected.pdf",
            verification_status=Document.VerificationStatus.REJECTED,
        )
        res = self._dashboard()
        self.assertEqual(res.context["pending_docs_count"], 0)
        self.assertEqual(res.context["rejected_docs_count"], 1)
        self.assertContains(res, "0 Pending &bull; 1 Rejected")

    def test_upcoming_deadline_count_is_not_pending_docs_count(self):
        Document.objects.create(
            student_profile=self.profile, document_type=Document.DocumentType.OTHER,
            original_filename="pending.pdf", storage_path="tests/pending.pdf",
            verification_status=Document.VerificationStatus.PENDING,
        )
        res = self._dashboard()
        self.assertEqual(res.context["upcoming_deadline_count"], 2)
        self.assertEqual(res.context["pending_docs_count"], 1)
        self.assertNotEqual(res.context["upcoming_deadline_count"], res.context["pending_docs_count"])

    def test_deadlines_include_today_and_exclude_expired(self):
        today = timezone.localdate()
        today_sch = Scholarship.objects.create(
            name="Today Deadline Aid", provider="Govt", description="d", category="Merit", amount=Decimal("1000"),
            application_deadline=today, is_active=True,
        )
        res = self._dashboard()
        names = [sch.name for sch in res.context["upcoming_deadlines"]]
        self.assertIn("Today Deadline Aid", names)
        self.assertIn("Eligible Future Aid", names)
        self.assertNotIn("Expired Aid", names)
        self.assertNotIn("Inactive Aid", names)
        self.assertEqual(res.context["upcoming_deadline_count"], 3)
        self.assertEqual(today_sch.application_deadline, today)

    def test_recommendations_only_include_eligible_scholarships_with_reasons(self):
        res = self._dashboard()
        matches = res.context["eligible_scholarships"]
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["scholarship"].pk, self.eligible_sch.pk)
        self.assertEqual(matches[0]["eligibility_status"], "Eligible")
        self.assertTrue(matches[0]["reasons"])
        self.assertEqual(matches[0]["reasons"][0]["ok"], True)
        self.assertContains(res, "Eligible Future Aid")
        self.assertContains(res, matches[0]["reasons"][0]["message"])
        self.assertNotContains(res, "{'ok'")
        self.assertNotContains(res, "Simulated top picks")
        self.assertNotContains(res, "AI Recommendations")

        rec_res = self.client.get(reverse("recommendations"))
        self.assertEqual(rec_res.status_code, 200)
        self.assertEqual(len(rec_res.context["eligible_matches"]), 1)
        self.assertContains(rec_res, "Eligible Future Aid")
        self.assertNotContains(rec_res, "High Score Aid")
        self.assertNotContains(rec_res, "Simulated Match Data")

    def test_saved_scholarships_are_not_shown_as_notifications(self):
        from saved_scholarships.models import SavedScholarship

        SavedScholarship.objects.create(student=self.user, scholarship=self.eligible_sch)
        res = self._dashboard()
        html = res.content.decode("utf-8")
        notif_section = html.split('id="dashboardNotificationsList"')[1].split("</section>")[0]
        saved_section = html.split('id="dashboardSavedList"')[1].split("</section>")[0]
        self.assertIn("No notifications yet.", notif_section)
        self.assertNotIn("Eligible Future Aid", notif_section)
        self.assertIn("Eligible Future Aid", saved_section)

    def test_active_scholarships_loaded_once(self):
        from django.test.utils import CaptureQueriesContext
        from django.db import connection

        with CaptureQueriesContext(connection) as queries:
            self._dashboard()
        scholarship_queries = [q["sql"] for q in queries.captured_queries if "FROM \"scholarships_scholarship\"" in q["sql"]]
        self.assertEqual(len(scholarship_queries), 1)

    def test_notification_data_is_real_and_not_fabricated(self):
        from notifications.models import Notification

        self.assertTrue(hasattr(Notification, "objects"))
        res = self._dashboard()
        self.assertEqual(res.context["unread_notifications_count"], 0)
        self.assertTrue(res.context["notifications_available"])
        self.assertEqual(res.context["recent_notifications"], [])
        self.assertContains(res, "No notifications yet.")

        note = Notification.objects.create(
            student=self.user,
            title="Verified certificate",
            message="Your certificate was approved.",
            notification_type=Notification.Type.DOCUMENT_VERIFICATION,
        )
        res = self._dashboard()
        self.assertEqual(res.context["unread_notifications_count"], 1)
        self.assertEqual([n.pk for n in res.context["recent_notifications"]], [note.pk])
        self.assertContains(res, "Verified certificate")
        self.assertContains(res, "unreadNotificationsCount: 1")

    def test_dashboard_javascript_uses_authoritative_server_values(self):
        dashboard_js = (Path(settings.BASE_DIR) / "static" / "js" / "dashboard.js").read_text(encoding="utf-8")
        main_js = (Path(settings.BASE_DIR) / "static" / "js" / "main.js").read_text(encoding="utf-8")
        self.assertNotIn("localStorage.setItem", dashboard_js)
        self.assertNotIn("window.localStorage", dashboard_js)
        self.assertIn("window.SCHONO_DASHBOARD", main_js)
        self.assertNotIn("Simulated top picks", self._dashboard().content.decode("utf-8"))

    def test_empty_states_render_when_no_records_exist(self):
        self.eligible_sch.delete()
        self.ineligible_sch.delete()
        self.expired_sch.delete()
        self.inactive_sch.delete()
        res = self._dashboard()
        self.assertContains(res, "No eligible scholarships found for your current profile.")
        self.assertContains(res, "No upcoming deadlines.")
        self.assertContains(res, "No tracked applications yet.")
        self.assertContains(res, "No saved scholarships yet.")
