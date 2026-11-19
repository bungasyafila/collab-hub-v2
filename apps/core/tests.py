from html.parser import HTMLParser
from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.community.models import Post
from apps.opportunities.models import Opportunity
from apps.projects.models import Project
from apps.skills.models import Skill, UserSkill


class PrimaryNavigationParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_primary = False
        self.active_items = []
        self.nav_items = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "nav" and attributes.get("aria-label") == "Menu utama":
            self.in_primary = True
        elif self.in_primary and tag == "a":
            self.nav_items.append(attributes.get("data-nav"))
            if attributes.get("aria-current") == "page":
                self.active_items.append(attributes.get("data-nav"))

    def handle_endtag(self, tag):
        if tag == "nav" and self.in_primary:
            self.in_primary = False


class HomePageTests(TestCase):
    def test_logged_out_home_renders_public_landing(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ide baik tumbuh saat bertemu")
        self.assertContains(response, "Temukan rekan pertamamu")
        self.assertContains(response, "Buat akun gratis")
        self.assertContains(response, "Belum ada peluang aktif")

    def test_logged_in_home_keeps_authenticated_dashboard(self):
        user = User.objects.create_user(username="home-member", email="home@example.test", password="safe-pass-123")
        self.client.force_login(user)

        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Selamat datang, home-member")
        self.assertNotContains(response, "Temukan rekan pertamamu")


class CustomUserTests(TestCase):
    def test_custom_user_hashes_password_and_defaults_to_student(self):
        user = User.objects.create_user(
            username="student-one",
            email="student@example.test",
            password="safe-local-password",
        )

        self.assertEqual(user.role, User.Role.STUDENT)
        self.assertTrue(user.check_password("safe-local-password"))
        self.assertNotEqual(user.password, "safe-local-password")


class ActiveNavigationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="navigator", email="navigator@example.test", password="safe-pass-123")
        self.client.force_login(self.user)

    def test_each_main_page_has_only_its_own_active_navigation_item(self):
        route_to_item = {
            "home": "home", "community-feed": "community", "people-search": "people",
            "opportunity-list": "opportunities", "project-list": "projects", "inbox": "messages",
            "recommendations": "recommendations",
        }
        for route_name, nav_name in route_to_item.items():
            with self.subTest(route=route_name):
                response = self.client.get(reverse(route_name))
                self.assertEqual(response.status_code, 200)
                parser = PrimaryNavigationParser()
                parser.feed(response.content.decode())
                self.assertEqual(parser.active_items, [nav_name])


class UnifiedRoleDashboardTests(TestCase):
    def test_superuser_home_shows_database_metrics_and_all_admin_charts(self):
        student = User.objects.create_user(username="dashboard-student", email="dashboard-student@example.test", password="safe-pass-123")
        lecturer = User.objects.create_user(username="dashboard-lecturer", email="dashboard-lecturer@example.test", password="safe-pass-123", role=User.Role.LECTURER)
        admin = User.objects.create_superuser(username="dashboard-root", email="dashboard-root@example.test", password="safe-pass-123")
        skill = Skill.objects.create(name="Python")
        UserSkill.objects.create(user=student, skill=skill)
        Project.objects.create(owner=student, title="Dashboard project", slug="dashboard-project")
        Opportunity.objects.create(owner=lecturer, title="Dashboard opportunity", slug="dashboard-opportunity", category=Opportunity.Category.RESEARCH, organization="Lab", summary="Riset", description="Riset data", deadline=timezone.localdate() + timedelta(days=12), source_name="Lab", source_url="https://example.test/research")
        Post.objects.create(author=student, content="Aktivitas dashboard.")

        self.client.force_login(admin)
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["admin_stats"], {"users": 3, "students": 2, "lecturers": 1, "projects": 1, "opportunities": 1, "skills": 1, "posts": 1})
        self.assertTrue(all(response.context["admin_charts"].values()))
        self.assertContains(response, "Ringkasan COLLAB HUB")
        self.assertContains(response, "Beranda")
        self.assertContains(response, "Manajemen Pengguna")
        self.assertContains(response, "DSA Analytics")
        self.assertContains(response, "Kualitas Data")
        self.assertContains(response, "Pengaturan Administrasi")

        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 200)

        parser = PrimaryNavigationParser()
        parser.feed(response.content.decode())
        for common_nav in ["home", "community", "people", "opportunities", "projects", "messages", "recommendations"]:
            self.assertIn(common_nav, parser.nav_items)
        for admin_nav in ["user_management", "analytics", "data_engineering", "admin_settings"]:
            self.assertIn(admin_nav, parser.nav_items)
        self.assertEqual(parser.active_items, ["home"])

    def test_student_lecturer_and_staff_non_superuser_cannot_access_admin_urls(self):
        users = [
            User.objects.create_user(username="ordinary-student", email="ordinary-student@example.test", password="safe-pass-123"),
            User.objects.create_user(username="ordinary-lecturer", email="ordinary-lecturer@example.test", password="safe-pass-123", role=User.Role.LECTURER),
            User.objects.create_user(username="staff-only", email="staff-only@example.test", password="safe-pass-123", is_staff=True),
        ]
        protected_urls = [
            reverse("user-management"), reverse("user-management-detail", args=[users[0].pk]),
            reverse("user-management-edit", args=[users[0].pk]), reverse("analytics-dashboard"),
            reverse("data-engineering-dashboard"), reverse("data-imports"),
        ]
        for user in users:
            with self.subTest(role=user.role, is_staff=user.is_staff):
                self.client.force_login(user)
                home = self.client.get(reverse("home"))
                self.assertEqual(home.status_code, 200)
                self.assertNotContains(home, "Manajemen Pengguna")
                self.assertNotContains(home, "DSA Analytics")
                for url in protected_urls:
                    self.assertEqual(self.client.get(url).status_code, 403, url)
                self.assertEqual(self.client.post(reverse("analytics-run-clustering")).status_code, 403)
                self.assertEqual(self.client.post(reverse("data-pipeline-run")).status_code, 403)
