from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.opportunities.models import Opportunity
from apps.skills.models import Skill, UserSkill


class AnalyticsDashboardTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(username="analyst", email="analyst@example.test", password="safe-analyst-password")
        self.member = User.objects.create_user(username="member", email="member@example.test", password="safe-member-password")

    def test_dashboard_is_superuser_only(self):
        lecturer = User.objects.create_user(username="lecturer", email="lecturer@example.test", password="safe-lecturer-password", role=User.Role.LECTURER)
        staff = User.objects.create_user(username="staff", email="staff@example.test", password="safe-staff-password", is_staff=True)
        for user in [self.member, lecturer, staff]:
            self.client.force_login(user)
            self.assertEqual(self.client.get(reverse("analytics-dashboard")).status_code, 403)
        self.client.force_login(self.admin)
        response = self.client.get(reverse("analytics-dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Belum ada data kebutuhan skill")
        self.assertContains(response, "feedback relevansi eksplisit")

    def test_dashboard_renders_charts_from_current_database_data(self):
        self.client.force_login(self.admin)
        skill = Skill.objects.create(name="Python")
        UserSkill.objects.create(user=self.member, skill=skill, proficiency=UserSkill.Proficiency.ADVANCED)
        self.member.profile.interests = "analisis data, pendidikan"
        self.member.profile.save()
        Opportunity.objects.create(
            owner=self.admin,
            title="Peluang analisis",
            slug="peluang-analisis",
            category=Opportunity.Category.RESEARCH,
            organization="Lab",
            summary="Analisis data",
            description="Peluang demo data.",
            deadline=timezone.localdate() + timedelta(days=14),
            source_name="Lab",
            source_url="https://example.test/peluang",
        ).skills.add(skill)
        response = self.client.get(reverse("analytics-dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(response.context["skill_chart"])
        self.assertIsNotNone(response.context["category_chart"])
        self.assertIsNotNone(response.context["proficiency_chart"])
        self.assertIsNotNone(response.context["interest_chart"])
        self.assertContains(response, "Peluang menurut kategori")

    def test_student_cannot_run_population_clustering_directly(self):
        self.client.force_login(self.member)
        response = self.client.post(reverse("analytics-run-clustering"))
        self.assertEqual(response.status_code, 403)

    def test_dashboard_builds_cluster_scatter_from_saved_model_run(self):
        from apps.analytics.models import ModelRun

        model_run = ModelRun.objects.create(
            algorithm="KMeans student skill segments", feature_version="skills-proficiency-v1",
            status=ModelRun.Status.SUCCEEDED,
            metrics={"users": 2, "n_clusters": 2, "silhouette_score": 0.6,
                     "clusters": [{"cluster": 0, "members": 1, "dominant_skills": []}, {"cluster": 1, "members": 1, "dominant_skills": []}],
                     "scatter_points": [{"x": -1.0, "y": 0.1, "cluster": 0}, {"x": 1.0, "y": -0.1, "cluster": 1}]},
            feature_summary={"eligible_profiles": 2},
        )
        self.client.force_login(self.admin)
        response = self.client.get(reverse("analytics-dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(response.context["cluster_chart"])
        self.assertContains(response, "Peta 2D profil hasil PCA")
        self.assertContains(response, "Jalankan K-Means")

    def test_plotly_bundle_is_served_locally(self):
        response = self.client.get(reverse("plotly-bundle"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("javascript", response["Content-Type"])
        self.assertIn("Plotly", response.content.decode("utf-8"))
