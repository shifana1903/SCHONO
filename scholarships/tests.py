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

    def _make_scholarship(self, name, deadline=None, **kwargs):
        defaults = dict(
            name=name, provider='P', description='d', category='C', amount=Decimal('1000'),
            education_level='Undergraduate', is_active=True, application_deadline=deadline,
        )
        defaults.update(kwargs)
        return Scholarship.objects.create(**defaults)

    def test_all_active_scholarships_evaluated_and_deadlines_limited_to_five(self):
        today = timezone.localdate()
        for idx in range(8):
            self._make_scholarship(
                f'Extra {idx}', today + timedelta(days=idx + 1),
                education_level='Undergraduate' if idx % 2 == 0 else 'Postgraduate',
                minimum_percentage=Decimal('60'),
            )
        res = self.client.get(reverse('dashboard'))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.context['scholarship_count'], 10)
        self.assertEqual(res.context['eligible_count'], 5)
        deadlines = list(res.context['upcoming_deadlines'])
        self.assertEqual(len(deadlines), 5)
        expected = list(Scholarship.objects.filter(
            is_active=True, application_deadline__gte=today
        ).order_by('application_deadline', 'name')[:5])
        self.assertEqual(deadlines, expected)

    def test_upcoming_deadlines_exclude_past_and_null_and_include_today(self):
        today = timezone.localdate()
        self._make_scholarship('Past One', today - timedelta(days=1))
        self._make_scholarship('Null Deadline', None)
        self._make_scholarship('Today One', today)
        self._make_scholarship('Future One', today + timedelta(days=2))
        res = self.client.get(reverse('dashboard'))
        names = [s.name for s in res.context['upcoming_deadlines']]
        self.assertEqual(names, ['Today One', 'Future One', 'Eligible One', 'Ineligible One'])
        self.assertNotIn('Past One', names)
        self.assertNotIn('Null Deadline', names)

    def test_upcoming_deadlines_preserve_ordering_and_five_item_limit(self):
        today = timezone.localdate()
        for idx, offset in enumerate([9, 2, 12, 4, 1, 7]):
            self._make_scholarship(f'Ordered {idx}', today + timedelta(days=offset))
        res = self.client.get(reverse('dashboard'))
        deadlines = list(res.context['upcoming_deadlines'])
        self.assertEqual(len(deadlines), 5)
        expected = list(Scholarship.objects.filter(
            is_active=True, application_deadline__gte=today
        ).order_by('application_deadline', 'name')[:5])
        self.assertEqual(deadlines, expected)
        self.assertEqual(
            [s.application_deadline for s in deadlines],
            sorted(s.application_deadline for s in deadlines),
        )

    def test_dashboard_executes_single_direct_scholarship_query(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        today = timezone.localdate()
        self._make_scholarship('Deadline Extra', today + timedelta(days=3))
        with CaptureQueriesContext(connection) as ctx:
            res = self.client.get(reverse('dashboard'))
        self.assertEqual(res.status_code, 200)
        direct_queries = [
            q['sql'] for q in ctx.captured_queries
            if 'FROM "scholarships_scholarship"' in q['sql']
        ]
        self.assertEqual(len(direct_queries), 1, direct_queries)
        self.assertNotIn('COUNT(*)', direct_queries[0])
        self.assertNotIn('LIMIT 5', direct_queries[0])
        self.assertEqual(res.context['scholarship_count'], 3)
        self.assertEqual(res.context['eligible_count'], 2)
        self.assertEqual(len(res.context['upcoming_deadlines']), 3)

    def test_dashboard_uses_controlled_eligibility_rules(self):
        self.profile.community_category = 'BC'
        self.profile.school_background = 'Government'
        self.profile.save(update_fields=['community_category', 'school_background'])
        today = timezone.localdate()
        self._make_scholarship('MBC Only', today + timedelta(days=5), community_eligibility='MBC')
        self._make_scholarship(
            'Government Aided Only', today + timedelta(days=6),
            school_background_eligibility='Government Aided',
        )
        res = self.client.get(reverse('dashboard'))
        self.assertEqual(res.context['eligible_count'], 1)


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


class EligibilityMatchingAccuracyTests(TestCase):
    """Regression tests for controlled, non-substring categorical matching."""

    def _profile(self, **overrides):
        data = dict(
            education_level='Undergraduate', course='B.E. CSE', department='CSE',
            current_academic_year='2nd Year', percentage=Decimal('80.00'),
            annual_family_income=Decimal('200000'), community_category='BC',
            school_background='Government', state='Tamil Nadu',
        )
        data.update(overrides)
        return StudentProfile(**data)

    def _scholarship(self, **overrides):
        data = dict(
            name='Matching Test Scholarship', provider='Govt', description='d', category='Merit',
            amount=Decimal('1000'), education_level=Scholarship.EducationLevel.ANY,
        )
        data.update(overrides)
        return Scholarship(**data)

    def test_bc_does_not_match_mbc_and_vice_versa(self):
        sch = self._scholarship(community_eligibility='MBC')
        self.assertEqual(check_eligibility(self._profile(community_category='BC'), sch)[0], 'Not Eligible')
        self.assertEqual(check_eligibility(self._profile(community_category='MBC'), sch)[0], 'Eligible')
        self.assertEqual(check_eligibility(self._profile(community_category='BC'), self._scholarship(community_eligibility='BC, MBC'))[0], 'Eligible')

    def test_community_categories_remain_distinct(self):
        categories = ['BC', 'MBC', 'SC', 'ST', 'OBC', 'DNC', 'EWS']
        for profile_category in categories:
            for allowed in categories:
                sch = self._scholarship(community_eligibility=allowed)
                expected = 'Eligible' if profile_category == allowed else 'Not Eligible'
                with self.subTest(profile=profile_category, allowed=allowed):
                    self.assertEqual(
                        check_eligibility(self._profile(community_category=profile_category), sch)[0],
                        expected,
                    )

    def test_government_does_not_match_government_aided(self):
        sch = self._scholarship(school_background_eligibility='Government Aided')
        self.assertEqual(check_eligibility(self._profile(school_background='Government'), sch)[0], 'Not Eligible')
        self.assertEqual(check_eligibility(self._profile(school_background='Government Aided'), sch)[0], 'Eligible')
        sch_govt = self._scholarship(school_background_eligibility='Government')
        self.assertEqual(check_eligibility(self._profile(school_background='Government Aided'), sch_govt)[0], 'Not Eligible')
        self.assertEqual(check_eligibility(self._profile(school_background='Govt'), sch_govt)[0], 'Eligible')
        self.assertEqual(
            check_eligibility(self._profile(school_background='Government-aided'), self._scholarship(school_background_eligibility='Govt Aided'))[0],
            'Eligible',
        )

    def test_it_does_not_match_digital_marketing(self):
        sch = self._scholarship(eligible_courses='Digital Marketing')
        self.assertEqual(check_eligibility(self._profile(course='IT', department='IT'), sch)[0], 'Not Eligible')
        self.assertEqual(
            check_eligibility(self._profile(course='Information Technology', department='IT'), self._scholarship(eligible_courses='IT'))[0],
            'Eligible',
        )
        self.assertEqual(check_eligibility(self._profile(course='IT', department='IT'), self._scholarship(eligible_courses='IT'))[0], 'Eligible')

    def test_me_does_not_match_commerce(self):
        sch = self._scholarship(eligible_departments='Commerce')
        self.assertEqual(check_eligibility(self._profile(department='ME'), sch)[0], 'Not Eligible')
        self.assertEqual(
            check_eligibility(self._profile(department='ME'), self._scholarship(eligible_departments='Mechanical Engineering'))[0],
            'Eligible',
        )
        self.assertEqual(
            check_eligibility(self._profile(course='B.Com', department=''), self._scholarship(eligible_departments='Commerce'))[0],
            'Eligible',
        )

    def test_cse_and_explicit_full_name_aliases(self):
        aliases = ['CSE', 'cse', ' CSE ', 'Computer Science', 'Computer Science and Engineering', 'Computer Science Engineering']
        for alias in aliases:
            sch = self._scholarship(eligible_courses=alias)
            with self.subTest(alias=alias):
                self.assertEqual(check_eligibility(self._profile(course='B.E. CSE', department='CSE'), sch)[0], 'Eligible')
                self.assertEqual(check_eligibility(self._profile(course='CSE', department=''), sch)[0], 'Eligible')
        self.assertEqual(
            check_eligibility(self._profile(course='B.Tech Information Technology'), self._scholarship(eligible_courses='IT'))[0],
            'Eligible',
        )

    def test_academic_year_canonicalization_for_years_one_to_four(self):
        year_groups = [
            ['1', '1st', 'First Year', 'I Year', 'Year 1'],
            ['2', '2nd', 'Second Year', 'II Year', 'Year 2'],
            ['3', '3rd', 'Third Year', 'III Year', 'Year 3'],
            ['4', '4th', 'Fourth Year', 'IV Year', 'Year 4'],
        ]
        for group in year_groups:
            for profile_year in group:
                for allowed_year in group:
                    sch = self._scholarship(eligible_academic_years=allowed_year)
                    with self.subTest(profile=profile_year, allowed=allowed_year):
                        self.assertEqual(check_eligibility(self._profile(current_academic_year=profile_year), sch)[0], 'Eligible')
        self.assertEqual(
            check_eligibility(self._profile(current_academic_year='1'), self._scholarship(eligible_academic_years='10th,11th,12th'))[0],
            'Not Eligible',
        )
        self.assertEqual(
            check_eligibility(self._profile(current_academic_year='2'), self._scholarship(eligible_academic_years='12'))[0],
            'Not Eligible',
        )

    def test_unknown_academic_year_labels_use_exact_matching_only(self):
        self.assertEqual(
            check_eligibility(self._profile(current_academic_year='Final Year'), self._scholarship(eligible_academic_years='Final Year'))[0],
            'Eligible',
        )
        self.assertEqual(
            check_eligibility(self._profile(current_academic_year='Final Year'), self._scholarship(eligible_academic_years='4th Year'))[0],
            'Not Eligible',
        )
        self.assertEqual(
            check_eligibility(self._profile(current_academic_year='10th'), self._scholarship(eligible_academic_years='10th'))[0],
            'Eligible',
        )
        self.assertEqual(
            check_eligibility(self._profile(current_academic_year='10th'), self._scholarship(eligible_academic_years='1'))[0],
            'Not Eligible',
        )

    def test_state_tn_tamil_nadu_alias_and_unrestricted_values(self):
        self.assertEqual(
            check_eligibility(self._profile(state='TN'), self._scholarship(eligible_states='Tamil Nadu'))[0], 'Eligible'
        )
        self.assertEqual(
            check_eligibility(self._profile(state='Tamil Nadu'), self._scholarship(eligible_states='TN'))[0], 'Eligible'
        )
        for unrestricted in ('All', 'All India', 'Any', 'All, Tamil Nadu'):
            with self.subTest(unrestricted=unrestricted):
                sch = self._scholarship(education_level='Undergraduate', eligible_states=unrestricted)
                status, reasons = check_eligibility(self._profile(state='Goa'), sch)
                self.assertEqual(status, 'Eligible')
                self.assertFalse(any('Eligible states' in r['message'] for r in reasons))
        self.assertEqual(
            check_eligibility(self._profile(state='Goa'), self._scholarship(eligible_states='Tamil Nadu'))[0],
            'Not Eligible',
        )

    def test_case_insensitive_whitespace_and_separators(self):
        sch = self._scholarship(
            eligible_courses='cse; IT\nMechanical',
            eligible_departments='  cse ; information technology ',
            eligible_academic_years=' 2nd year ; third year ',
            community_eligibility=' bc ; MBC ',
            school_background_eligibility=' GOVERNMENT ',
            eligible_states=' tamil nadu ',
        )
        profile = self._profile(
            course='  b.e. cse  ', department='  CSE ', current_academic_year=' 2 ',
            community_category=' Bc ', school_background=' Government ', state=' tamil nadu ',
        )
        status, reasons = check_eligibility(profile, sch)
        self.assertEqual(status, 'Eligible')
        self.assertTrue(all(isinstance(r, dict) and {'ok', 'message'} <= set(r) for r in reasons))

    def test_empty_criteria_remain_unrestricted(self):
        sch = self._scholarship()
        status, reasons = check_eligibility(self._profile(), sch)
        self.assertEqual(status, 'Additional Information Required')
        self.assertEqual(len(reasons), 1)
        self.assertIsNone(reasons[0]['ok'])

        sch_with_level = self._scholarship(education_level='Undergraduate')
        self.assertEqual(check_eligibility(self._profile(), sch_with_level)[0], 'Eligible')
        self.assertEqual(
            check_eligibility(self._profile(education_level='Postgraduate'), sch_with_level)[0],
            'Not Eligible',
        )

    def test_missing_profile_fields_return_additional_information_required(self):
        fields = {
            'education_level': {'education_level': 'Undergraduate'},
            'course': {'eligible_courses': 'CSE'},
            'department': {'eligible_departments': 'CSE'},
            'current_academic_year': {'eligible_academic_years': '2nd Year'},
            'community_category': {'community_eligibility': 'BC'},
            'school_background': {'school_background_eligibility': 'Government'},
            'state': {'eligible_states': 'Tamil Nadu'},
            'percentage': {'minimum_percentage': Decimal('60')},
            'annual_family_income': {'maximum_annual_family_income': Decimal('500000')},
        }
        for field, criteria in fields.items():
            with self.subTest(missing=field):
                overrides = {field: None if field in ('percentage', 'annual_family_income') else ''}
                if field == 'department':
                    # Department falls back to course, so both must be blank to be missing.
                    overrides['course'] = ''
                profile = self._profile(**overrides)
                status, reasons = check_eligibility(profile, self._scholarship(**criteria))
                self.assertEqual(status, 'Additional Information Required')
                self.assertTrue(any(r['ok'] is None for r in reasons))

    def test_existing_score_fallback_income_and_reason_structure_preserved(self):
        sch = self._scholarship(minimum_percentage=Decimal('60'), maximum_annual_family_income=Decimal('500000'))
        profile = self._profile(percentage=None, cgpa_percentage=Decimal('75.00'))
        status, reasons = check_eligibility(profile, sch)
        self.assertEqual(status, 'Eligible')
        self.assertTrue(any('Academic score' in r['message'] for r in reasons))
        self.assertTrue(any('Annual family income' in r['message'] for r in reasons))
        self.assertTrue(all(set(r) == {'ok', 'message'} for r in reasons))

        profile = self._profile(percentage=None, cgpa_percentage=None, cgpa=Decimal('7.5'))
        self.assertEqual(check_eligibility(profile, sch)[0], 'Eligible')

        profile = self._profile(percentage=Decimal('55.00'), annual_family_income=Decimal('600000'))
        status, reasons = check_eligibility(profile, sch)
        self.assertEqual(status, 'Not Eligible')
        self.assertEqual(sum(1 for r in reasons if r['ok'] is False), 2)


class EligibilityEngineAlignmentTests(TestCase):
    """Phase 7B.9B: verify Phase 7B.8A matching semantics remain intact."""

    def _profile(self, **overrides):
        data = dict(
            education_level='Undergraduate', course='B.E. CSE', department='CSE',
            current_academic_year='2nd Year', percentage=Decimal('80.00'),
            annual_family_income=Decimal('200000'), community_category='BC',
            school_background='Government', state='Tamil Nadu',
        )
        data.update(overrides)
        return StudentProfile(**data)

    def _scholarship(self, **overrides):
        data = dict(
            name='Alignment Scholarship', provider='Govt', description='d', category='Merit',
            amount=Decimal('1000'), education_level=Scholarship.EducationLevel.ANY,
        )
        data.update(overrides)
        return Scholarship(**data)

    def test_dnc_only_criteria_do_not_match_mbc_and_aliases_remain(self):
        dnc_sch = self._scholarship(community_eligibility='DNC')
        self.assertEqual(check_eligibility(self._profile(community_category='MBC'), dnc_sch)[0], 'Not Eligible')
        self.assertEqual(check_eligibility(self._profile(community_category='DNC'), dnc_sch)[0], 'Eligible')
        self.assertEqual(check_eligibility(self._profile(community_category=' BC '), self._scholarship(community_eligibility='bc; MBC'))[0], 'Eligible')
        self.assertEqual(check_eligibility(self._profile(community_category='SC'), self._scholarship(community_eligibility='All'))[0], 'Eligible')

    def test_diploma_and_iti_education_levels_are_distinct(self):
        profile_iti = self._profile(education_level='ITI')
        profile_diploma = self._profile(education_level='Diploma')
        iti_sch = self._scholarship(education_level=Scholarship.EducationLevel.ITI)
        diploma_sch = self._scholarship(education_level=Scholarship.EducationLevel.DIPLOMA)
        self.assertEqual(check_eligibility(profile_iti, iti_sch)[0], 'Eligible')
        self.assertEqual(check_eligibility(profile_diploma, iti_sch)[0], 'Not Eligible')
        self.assertEqual(check_eligibility(profile_diploma, diploma_sch)[0], 'Eligible')
        self.assertEqual(check_eligibility(profile_iti, diploma_sch)[0], 'Not Eligible')
        self.assertEqual(
            check_eligibility(profile_iti, self._scholarship(education_level='Any', eligible_states='Tamil Nadu'))[0],
            'Eligible',
        )

    def test_final_year_is_not_mapped_to_fourth_year(self):
        final_year_profile = self._profile(current_academic_year='Final Year')
        self.assertEqual(
            check_eligibility(final_year_profile, self._scholarship(eligible_academic_years='Final Year'))[0],
            'Eligible',
        )
        status, reasons = check_eligibility(final_year_profile, self._scholarship(eligible_academic_years='4th Year'))
        self.assertEqual(status, 'Not Eligible')
        self.assertIn('Eligible academic years: 4th Year.', [r['message'] for r in reasons])

    def test_course_department_aliases_and_no_bidirectional_substring(self):
        self.assertEqual(
            check_eligibility(self._profile(course='B.Tech IT', department='IT'), self._scholarship(eligible_courses='Information Technology'))[0],
            'Eligible',
        )
        self.assertEqual(
            check_eligibility(self._profile(course='Digital Marketing', department='Marketing'), self._scholarship(eligible_courses='IT'))[0],
            'Not Eligible',
        )
        self.assertEqual(
            check_eligibility(self._profile(department='ME'), self._scholarship(eligible_departments='Commerce'))[0],
            'Not Eligible',
        )

    def test_numeric_income_limit_boundary_and_category_not_used(self):
        sch = self._scholarship(maximum_annual_family_income=Decimal('200000'))
        status, reasons = check_eligibility(self._profile(annual_family_income=Decimal('200000'), income_category='Above 8L'), sch)
        self.assertEqual(status, 'Eligible')
        self.assertTrue(any(r['message'] == 'Annual family income is within the allowed limit.' for r in reasons))
        self.assertEqual(
            check_eligibility(self._profile(annual_family_income=Decimal('200000.01'), income_category='Below 1 Lakh'), sch)[0],
            'Not Eligible',
        )

    def test_percentage_cgpa_fallback_and_minimum_cgpa_check(self):
        sch = self._scholarship(minimum_percentage=Decimal('60'), minimum_cgpa=Decimal('7.5'))
        profile = self._profile(percentage=Decimal('65.00'), cgpa=Decimal('7.00'))
        status, reasons = check_eligibility(profile, sch)
        self.assertEqual(status, 'Not Eligible')
        self.assertTrue(any('Academic score' in r['message'] and r['ok'] is True for r in reasons))
        self.assertTrue(any('CGPA' in r['message'] and r['ok'] is False for r in reasons))
        self.assertTrue(all(set(r) == {'ok', 'message'} for r in reasons))

        # Preserve existing indicative cgpa * 10 fallback when no percentage is recorded.
        fallback_profile = self._profile(percentage=None, cgpa_percentage=None, cgpa=Decimal('8.0'))
        self.assertEqual(
            check_eligibility(fallback_profile, self._scholarship(minimum_percentage=Decimal('75')))[0],
            'Eligible',
        )
