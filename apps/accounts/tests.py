from django.test import TestCase
from django.urls import reverse

from apps.projects.models import Project
from apps.skills.models import Skill, UserSkill
from .models import User


class AccountFlowTests(TestCase):
    def test_login_and_password_reset_pages_render(self):
        self.assertEqual(self.client.get(reverse("login")).status_code, 200)
        self.assertEqual(self.client.get(reverse("password-reset")).status_code, 200)
        self.assertEqual(self.client.get(reverse("password-reset-done")).status_code, 200)

    def test_password_reset_request_returns_confirmation_page(self):
        User.objects.create_user(username="reset-user", email="reset@example.test", password="safe-pass-123")
        response = self.client.post(reverse("password-reset"), {"email": "reset@example.test"})
        self.assertRedirects(response, reverse("password-reset-done"))

    def test_registration_creates_hashed_user_and_profile(self):
        response = self.client.post(reverse("register"), {
            "username": "arunika", "email": "ARUNIKA@example.test", "first_name": "Aru",
            "last_name": "Nika", "role": User.Role.STUDENT, "institution": "Kampus Contoh",
            "field_of_study": "Informatika", "password1": "Sunrise!River2026",
            "password2": "Sunrise!River2026",
        })

        self.assertRedirects(response, reverse("profile"))
        user = User.objects.get(username="arunika")
        self.assertEqual(user.email, "arunika@example.test")
        self.assertTrue(user.check_password("Sunrise!River2026"))
        self.assertTrue(hasattr(user, "profile"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_registration_rejects_mismatched_passwords(self):
        response = self.client.post(reverse("register"), {
            "username": "arunika", "email": "arunika@example.test", "first_name": "Aru",
            "role": User.Role.STUDENT, "password1": "Sunrise!River2026", "password2": "Different!2026",
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Kata sandi tidak sama.")
        self.assertFalse(User.objects.filter(username="arunika").exists())

    def test_logout_requires_post(self):
        response = self.client.get(reverse("logout"))
        self.assertEqual(response.status_code, 405)


class UserManagementTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(username="root", email="root@example.test", password="safe-root-pass-123")
        self.student = User.objects.create_user(username="student-one", email="student-one@example.test", password="safe-user-pass-123", first_name="Alya")
        self.lecturer = User.objects.create_user(username="lecturer-one", email="lecturer-one@example.test", password="safe-user-pass-123", role=User.Role.LECTURER)
        self.skill = Skill.objects.create(name="Python")
        UserSkill.objects.create(user=self.student, skill=self.skill, proficiency=UserSkill.Proficiency.ADVANCED)
        self.project = Project.objects.create(owner=self.student, title="Riset Mahasiswa", slug="riset-mahasiswa")

    def test_superuser_can_search_filter_and_view_account_details(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("user-management"), {"q": "Alya", "role": User.Role.STUDENT})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "student-one")
        self.assertNotContains(response, "lecturer-one")

        response = self.client.get(reverse("user-management-detail", args=[self.student.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Python")
        self.assertContains(response, "Riset Mahasiswa")

    def test_superuser_can_update_account_information_and_active_status(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("user-management-edit", args=[self.student.pk]), {
            "first_name": "Alya Baru", "last_name": "Putri", "email": "alya-updated@example.test",
            "role": User.Role.LECTURER, "institution": "Kampus Baru", "field_of_study": "Data Science",
            "is_active": "",
        })
        self.assertRedirects(response, reverse("user-management-detail", args=[self.student.pk]))
        self.student.refresh_from_db()
        self.assertEqual(self.student.first_name, "Alya Baru")
        self.assertEqual(self.student.role, User.Role.LECTURER)
        self.assertEqual(self.student.institution, "Kampus Baru")
        self.assertFalse(self.student.is_active)
        self.assertTrue(self.student.has_usable_password())

    def test_superuser_cannot_deactivate_current_account_or_last_superuser(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("user-management-edit", args=[self.admin.pk]), {
            "first_name": "Root", "last_name": "", "email": self.admin.email, "role": User.Role.STUDENT,
            "institution": "", "field_of_study": "", "is_active": "",
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "tidak dapat dinonaktifkan")
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_student_and_lecturer_cannot_access_user_management_urls(self):
        protected = [
            reverse("user-management"),
            reverse("user-management-detail", args=[self.student.pk]),
            reverse("user-management-edit", args=[self.student.pk]),
        ]
        for user in [self.student, self.lecturer]:
            self.client.force_login(user)
            for url in protected:
                with self.subTest(username=user.username, url=url):
                    self.assertEqual(self.client.get(url).status_code, 403)
