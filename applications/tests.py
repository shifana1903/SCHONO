from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.utils import timezone
from django.test import TestCase
from django.urls import reverse

from scholarships.models import Scholarship
from students.models import StudentProfile

from .models import Application


class ApplicationTrackingTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='a@example.com', email='a@example.com', password='StrongPass123!')
        self.other = User.objects.create_user(username='b@example.com', email='b@example.com', password='StrongPass123!')
        self.profile = StudentProfile.objects.create(user=self.user, full_name='A', email='a@example.com')
        self.other_profile = StudentProfile.objects.create(user=self.other, full_name='B', email='b@example.com')
        self.sch = Scholarship.objects.create(name='Track Me', provider='P', description='d', category='C', amount=Decimal('1'), is_active=True)

    def test_track_application_creates_record(self):
        self.client.force_login(self.user)
        res = self.client.post(reverse('application_track', args=[self.sch.id]), {
            'application_status': 'Applied', 'applied_date': '2026-12-01', 'application_reference_number': 'REF1', 'student_remarks': 'done'
        })
        self.assertEqual(res.status_code, 302)
        app = Application.objects.get(student_profile=self.profile, scholarship=self.sch)
        self.assertEqual(app.application_status, 'Applied')
        self.assertEqual(app.application_reference_number, 'REF1')

    def test_duplicate_application_prevented(self):
        Application.objects.create(student_profile=self.profile, scholarship=self.sch)
        self.client.force_login(self.user)
        self.client.post(reverse('application_track', args=[self.sch.id]), {'application_status': 'Under Review'})
        self.assertEqual(Application.objects.filter(student_profile=self.profile, scholarship=self.sch).count(), 1)

    def test_tracking_requires_login(self):
        res = self.client.post(reverse('application_track', args=[self.sch.id]), {'application_status': 'Applied'})
        self.assertEqual(res.status_code, 302)
        self.assertIn(reverse('login'), res['Location'])

    def test_user_cannot_see_other_users_application_in_tracking_page(self):
        Application.objects.create(
            student_profile=self.other_profile, scholarship=self.sch,
            application_status='Applied', application_reference_number='REF-OTHER',
        )
        self.client.force_login(self.user)
        res = self.client.get(reverse('application_tracking'))
        self.assertEqual(res.status_code, 200)
        self.assertNotContains(res, 'REF-OTHER')

    def test_invalid_future_applied_date_rejected(self):
        self.client.force_login(self.user)
        future = (timezone.localdate() + timedelta(days=10)).isoformat()
        self.client.post(reverse('application_track', args=[self.sch.id]), {
            'application_status': 'Applied', 'applied_date': future,
        })
        app = Application.objects.get(student_profile=self.profile, scholarship=self.sch)
        self.assertIsNone(app.applied_date)

    def test_tracking_endpoint_requires_post(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse('application_track', args=[self.sch.id])).status_code, 405)
