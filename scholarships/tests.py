from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from students.models import StudentProfile

from .models import Scholarship
from .services import check_eligibility


class ScholarshipModelTests(TestCase):
    def test_create_scholarship(self):
        sch = Scholarship.objects.create(
            name='Merit Aid', provider='Govt', description='desc', category='Merit',
            amount=Decimal('10000.00'), education_level='Undergraduate', is_active=True
        )
        self.assertEqual(str(sch), 'Merit Aid')
        self.assertIn(sch.deadline_status, ['Open', 'Upcoming', 'Closed'])


class ScholarshipViewTests(TestCase):
    def setUp(self):
        today = timezone.localdate()
        self.open_sch = Scholarship.objects.create(
            name='Open Scholarship', provider='Provider A', description='Open', category='Merit',
            amount=Decimal('25000'), education_level='Undergraduate', eligible_states='Tamil Nadu',
            minimum_percentage=Decimal('60'), maximum_annual_family_income=Decimal('500000'),
            application_deadline=today + timedelta(days=20), is_active=True,
        )
        self.closed_sch = Scholarship.objects.create(
            name='Closed Scholarship', provider='Provider B', description='Closed', category='Need',
            amount=Decimal('10000'), education_level='Undergraduate', application_deadline=today - timedelta(days=1), is_active=True,
        )
        self.inactive = Scholarship.objects.create(
            name='Hidden Scholarship', provider='Provider C', description='Hidden', category='Merit',
            amount=Decimal('5000'), is_active=False,
        )

    def test_search_page_lists_active_scholarships(self):
        res = self.client.get(reverse('scholarship_search'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Open Scholarship')
        self.assertContains(res, 'Closed Scholarship')
        self.assertNotContains(res, 'Hidden Scholarship')

    def test_search_filter_by_name(self):
        res = self.client.get(reverse('scholarship_search'), {'q': 'Open'})
        self.assertContains(res, 'Open Scholarship')
        self.assertNotContains(res, 'Closed Scholarship')

    def test_detail_page_shows_dynamic_data(self):
        res = self.client.get(reverse('scholarship_detail_by_id', args=[self.open_sch.id]))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Open Scholarship')
        self.assertContains(res, 'Provider A')


class EligibilityServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='e@example.com', email='e@example.com', password='StrongPass123!')
        self.profile = StudentProfile.objects.create(
            user=self.user, full_name='E', email='e@example.com', education_level='Undergraduate',
            course='B.E. CSE', department='CSE', current_academic_year='2nd Year', percentage=Decimal('80.00'),
            annual_family_income=Decimal('200000'), community_category='BC', school_background='Government', state='Tamil Nadu'
        )
        self.sch = Scholarship.objects.create(
            name='Rule Scholarship', provider='Govt', description='d', category='Merit', amount=Decimal('1000'),
            education_level='Undergraduate', minimum_percentage=Decimal('60'), maximum_annual_family_income=Decimal('500000'),
            community_eligibility='BC,MBC', school_background_eligibility='Government', eligible_states='Tamil Nadu', is_active=True
        )

    def test_eligible_when_profile_matches(self):
        status, reasons = check_eligibility(self.profile, self.sch)
        self.assertEqual(status, 'Eligible')
        self.assertTrue(any(r['ok'] is True for r in reasons))

    def test_not_eligible_when_income_too_high(self):
        self.profile.annual_family_income = Decimal('900000')
        self.profile.save()
        status, _ = check_eligibility(self.profile, self.sch)
        self.assertEqual(status, 'Not Eligible')

    def test_missing_info_when_required_profile_fields_missing(self):
        self.profile.community_category = ''
        self.profile.percentage = None
        self.profile.cgpa = None
        self.profile.save()
        status, reasons = check_eligibility(self.profile, self.sch)
        self.assertEqual(status, 'Additional Information Required')
        self.assertTrue(any(r['ok'] is None for r in reasons))

    def test_eligibility_result_displayed_on_detail_page(self):
        self.client.force_login(self.user)
        res = self.client.get(reverse('scholarship_detail_by_id', args=[self.sch.id]))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Eligible')
        self.assertContains(res, 'Academic score')

    def test_missing_profile_fields_never_claim_eligible(self):
        self.profile.community_category = ''
        self.profile.save()
        self.client.force_login(self.user)
        res = self.client.get(reverse('scholarship_detail_by_id', args=[self.sch.id]))
        self.assertContains(res, 'Additional Information Required')


class ScholarshipFilterAndPaginationTests(TestCase):
    def setUp(self):
        today = timezone.localdate()
        self.scholarships = []
        for idx in range(11):
            self.scholarships.append(
                Scholarship.objects.create(
                    name=f'Aid {idx}',
                    provider=f'Provider {idx}',
                    description='Description',
                    category='Merit' if idx % 2 == 0 else 'Need',
                    amount=Decimal((idx + 1) * 5000),
                    education_level='Undergraduate',
                    eligible_states='Tamil Nadu',
                    application_start_date=today - timedelta(days=2),
                    application_deadline=today + timedelta(days=10),
                    is_active=True,
                )
            )
        self.upcoming = Scholarship.objects.create(
            name='Future Aid', provider='Provider Z', description='Desc', category='Merit',
            amount=Decimal('1000'), education_level='Postgraduate', eligible_states='Kerala',
            application_start_date=today + timedelta(days=5),
            application_deadline=today + timedelta(days=40), is_active=True,
        )

    def test_pagination_shows_nine_per_page(self):
        res = self.client.get(reverse('scholarship_search'))
        self.assertEqual(len(res.context['scholarships']), 9)
        self.assertEqual(res.context['page_obj'].paginator.count, 12)
        res2 = self.client.get(reverse('scholarship_search'), {'page': 2})
        self.assertEqual(len(res2.context['scholarships']), 3)

    def test_filter_by_category_amount_and_level(self):
        res = self.client.get(reverse('scholarship_search'), {'category': 'Merit', 'max_amount': '15000'})
        names = [s.name for s in res.context['scholarships']]
        self.assertIn('Aid 0', names)
        self.assertIn('Aid 2', names)
        self.assertNotIn('Aid 4', names)
        res2 = self.client.get(reverse('scholarship_search'), {'education_level': 'Postgraduate'})
        self.assertEqual([s.name for s in res2.context['scholarships']], ['Future Aid'])

    def test_filter_by_state_and_clear_filters(self):
        res = self.client.get(reverse('scholarship_search'), {'state': 'Kerala'})
        self.assertContains(res, 'Future Aid')
        self.assertNotContains(res, 'Aid 0')
        clear = self.client.get(reverse('scholarship_search'))
        self.assertContains(clear, 'Aid 0')
        self.assertContains(clear, 'Clear Filters')

    def test_scholarship_model_rejects_unsafe_application_url(self):
        sch = Scholarship(
            name='Bad URL', provider='P', description='d', category='C', amount=Decimal('1'),
            application_url='javascript:alert(1)',
        )
        from django.core.exceptions import ValidationError
        with self.assertRaises(ValidationError) as ctx:
            sch.full_clean()
        self.assertIn('application_url', ctx.exception.message_dict)


class DashboardStatisticsTests(TestCase):
    def setUp(self):
        today = timezone.localdate()
        self.user = User.objects.create_user(username='d@example.com', email='d@example.com', password='StrongPass123!')
        self.profile = StudentProfile.objects.create(
            user=self.user, full_name='D', email='d@example.com', education_level='Undergraduate',
            percentage=Decimal('85'), annual_family_income=Decimal('150000'), state='Tamil Nadu',
        )
        from documents.models import Document
        for doc_type in Document.required_type_values():
            Document.objects.create(
                student_profile=self.profile,
                document_type=doc_type,
                original_filename=f'{doc_type}.pdf',
                storage_path=f'tests/{doc_type}.pdf',
                verification_status=Document.VerificationStatus.APPROVED,
            )
        self.eligible_sch = Scholarship.objects.create(
            name='Eligible One', provider='P', description='d', category='C', amount=Decimal('1000'),
            education_level='Undergraduate', minimum_percentage=Decimal('60'), is_active=True,
            application_deadline=today + timedelta(days=15),
        )
        Scholarship.objects.create(
            name='Ineligible One', provider='P', description='d', category='C', amount=Decimal('1000'),
            education_level='Postgraduate', is_active=True,
            application_deadline=today + timedelta(days=30),
        )
        Scholarship.objects.create(
            name='Inactive One', provider='P', description='d', category='C', amount=Decimal('1000'),
            is_active=False,
        )
        from saved_scholarships.models import SavedScholarship
        from applications.models import Application
        SavedScholarship.objects.create(student=self.user, scholarship=self.eligible_sch)
        Application.objects.create(
            student_profile=self.profile, scholarship=self.eligible_sch,
            application_status=Application.Status.APPLIED, applied_date=today,
        )
        self.client.force_login(self.user)

    def test_dashboard_shows_real_counts_and_deadlines(self):
        res = self.client.get(reverse('dashboard'))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.context['scholarship_count'], 2)
        self.assertEqual(res.context['eligible_count'], 1)
        self.assertEqual(res.context['saved_count'], 1)
        self.assertEqual(res.context['application_count'], 1)
        self.assertEqual(len(res.context['upcoming_deadlines']), 2)
        self.assertContains(res, 'Eligible One')
        self.assertNotContains(res, 'Inactive One')


class AdminAccessTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(username='staff@example.com', email='staff@example.com', password='StrongPass123!', is_staff=True)
        self.student = User.objects.create_user(username='stud@example.com', email='stud@example.com', password='StrongPass123!')

    def test_staff_can_access_registered_admin_lists(self):
        from django.contrib.auth.models import Permission
        perms = Permission.objects.filter(
            content_type__app_label__in=['scholarships', 'saved_scholarships', 'applications']
        )
        self.staff.user_permissions.set(perms)
        self.client.force_login(self.staff)
        for path in (
            '/admin/scholarships/scholarship/',
            '/admin/saved_scholarships/savedscholarship/',
            '/admin/applications/application/',
        ):
            res = self.client.get(path)
            self.assertEqual(res.status_code, 200, path)

    def test_staff_without_model_permissions_cannot_access_admin_lists(self):
        self.client.force_login(self.staff)
        res = self.client.get('/admin/scholarships/scholarship/')
        self.assertEqual(res.status_code, 403)

    def test_non_staff_cannot_access_admin_lists(self):
        self.client.force_login(self.student)
        res = self.client.get('/admin/scholarships/scholarship/')
        self.assertEqual(res.status_code, 302)
        self.assertIn('/admin/login/', res['Location'])
