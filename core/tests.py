from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from core.models import StudentProfile, Course, Examination, Mark, TeacherProfile

User = get_user_model()

class StudentManagementSystemTests(TestCase):

    def setUp(self):
        # Create standard admin, teacher, student users
        self.admin_user = User.objects.create_user(
            username="admin_test", password="password123", role="ADMIN"
        )
        self.teacher_user = User.objects.create_user(
            username="teacher_test", password="password123", role="TEACHER"
        )
        self.teacher_profile = TeacherProfile.objects.create(user=self.teacher_user)
        
        self.student_user = User.objects.create_user(
            username="student_test", password="password123", role="STUDENT"
        )
        self.student_profile = StudentProfile.objects.create(
            user=self.student_user, roll_number="TEST-001"
        )

        self.course = Course.objects.create(
            name="Test Programming", code="TEST-101", teacher=self.teacher_profile
        )

    def test_user_roles(self):
        self.assertTrue(self.admin_user.is_admin())
        self.assertFalse(self.admin_user.is_student())
        
        self.assertTrue(self.teacher_user.is_teacher())
        
        self.assertTrue(self.student_user.is_student())
        self.assertFalse(self.student_user.is_admin())

    def test_automatic_grade_calculation(self):
        exam = Examination.objects.create(
            name="Final Test", course=self.course, date="2026-07-15", time="14:00", max_marks=100
        )
        
        # Test A+ grade (95%)
        mark_aplus = Mark.objects.create(
            student=self.student_profile, examination=exam, marks_obtained=95.0
        )
        self.assertEqual(mark_aplus.grade, 'A+')
        mark_aplus.delete()
        
        # Test C grade (65%)
        mark_c = Mark.objects.create(
            student=self.student_profile, examination=exam, marks_obtained=65.0
        )
        self.assertEqual(mark_c.grade, 'C')
        mark_c.delete()
        
        # Test F grade (35%)
        mark_f = Mark.objects.create(
            student=self.student_profile, examination=exam, marks_obtained=35.0
        )
        self.assertEqual(mark_f.grade, 'F')

    def test_unauthenticated_redirect(self):
        # Accessing dashboard without login redirects to login
        response = self.client.get(reverse('student_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)

    def test_dashboard_redirects_by_role(self):
        # Login as student and check redirect
        self.client.login(username="student_test", password="password123")
        response = self.client.get(reverse('dashboard_redirect'))
        self.assertRedirects(response, reverse('student_dashboard'))
        self.client.logout()

        # Login as teacher and check redirect
        self.client.login(username="teacher_test", password="password123")
        response = self.client.get(reverse('dashboard_redirect'))
        self.assertRedirects(response, reverse('teacher_dashboard'))
        self.client.logout()
