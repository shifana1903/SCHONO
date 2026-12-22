from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from scholarships.models import Scholarship
from students.models import StudentProfile

from .models import SavedScholarship


class SavedScholarshipTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='s@example.com', email='s@example.com', password='StrongPass123!')
        self.other = User.objects.create_user(username='o@example.com', email='o@example.com', password='StrongPass123!')
        StudentProfile.objects.create(user=self.user, full_name='S', email='s@example.com')
        StudentProfile.objects.create(user=self.other, full_name='O', email='o@example.com')
        self.sch = Scholarship.objects.create(name='Save Me', provider='P', description='d', category='C', amount=Decimal('1'), is_active=True)

    def test_save_and_remove_scholarship(self):
        self.client.force_login(self.user)
        res = self.client.post(reverse('scholarship_save', args=[self.sch.id]), {'next': reverse('scholarship_search')})
        self.assertEqual(res.status_code, 302)
        self.assertTrue(SavedScholarship.objects.filter(student=self.user, scholarship=self.sch).exists())
        res2 = self.client.post(reverse('scholarship_unsave', args=[self.sch.id]), {'next': reverse('saved_scholarships')})
        self.assertEqual(res2.status_code, 302)
        self.assertFalse(SavedScholarship.objects.filter(student=self.user, scholarship=self.sch).exists())

    def test_duplicate_save_prevented(self):
        self.client.force_login(self.user)
        self.client.post(reverse('scholarship_save', args=[self.sch.id]))
        self.client.post(reverse('scholarship_save', args=[self.sch.id]))
        self.assertEqual(SavedScholarship.objects.filter(student=self.user, scholarship=self.sch).count(), 1)

    def test_saved_page_shows_only_own_items(self):
        SavedScholarship.objects.create(student=self.user, scholarship=self.sch)
        sch2 = Scholarship.objects.create(name='Other Save', provider='P', description='d', category='C', amount=Decimal('1'), is_active=True)
        SavedScholarship.objects.create(student=self.other, scholarship=sch2)
        self.client.force_login(self.user)
        res = self.client.get(reverse('saved_scholarships'))
        self.assertContains(res, 'Save Me')
        self.assertNotContains(res, 'Other Save')

    def test_saved_page_requires_login(self):
        res = self.client.get(reverse('saved_scholarships'))
        self.assertEqual(res.status_code, 302)

    def test_student_cannot_remove_other_students_saved_scholarship(self):
        SavedScholarship.objects.create(student=self.other, scholarship=self.sch)
        self.client.force_login(self.user)
        self.client.post(reverse('scholarship_unsave', args=[self.sch.id]))
        self.assertTrue(SavedScholarship.objects.filter(student=self.other, scholarship=self.sch).exists())

    def test_unsafe_next_redirect_is_rejected(self):
        self.client.force_login(self.user)
        res = self.client.post(
            reverse('scholarship_save', args=[self.sch.id]),
            {'next': 'https://evil.example.com/phish'},
        )
        self.assertEqual(res.status_code, 302)
        self.assertNotIn('evil.example.com', res['Location'])

    def test_save_and_remove_require_post(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse('scholarship_save', args=[self.sch.id])).status_code, 405)
        self.assertEqual(self.client.get(reverse('scholarship_unsave', args=[self.sch.id])).status_code, 405)

    def test_csrf_required_for_save(self):
        client = self.__class__.client_class(enforce_csrf_checks=True)
        client.force_login(self.user)
        res = client.post(reverse('scholarship_save', args=[self.sch.id]))
        self.assertEqual(res.status_code, 403)
        self.assertFalse(SavedScholarship.objects.filter(student=self.user, scholarship=self.sch).exists())
