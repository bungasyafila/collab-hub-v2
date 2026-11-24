from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.analytics.models import ModelRun
from apps.opportunities.models import Opportunity
from apps.projects.models import Project, ProjectMember, ProjectSkillRequirement
from apps.recommendations.models import RecommendationEvent
from apps.skills.models import Skill, UserSkill


class RecommendationPageTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user(username="student", email="student@example.test", password="safe-pass-123", field_of_study="Informatika")
        self.owner = User.objects.create_user(username="owner", email="owner@example.test", password="safe-pass-123")
        self.python = Skill.objects.create(name="Python")
        self.design = Skill.objects.create(name="UI Design")
        UserSkill.objects.create(user=self.student, skill=self.python, proficiency=UserSkill.Proficiency.ADVANCED)
        UserSkill.objects.create(user=self.owner, skill=self.design, proficiency=UserSkill.Proficiency.ADVANCED)
        self.opportunity = Opportunity.objects.create(
            owner=self.owner, title="Proyek Data Kampus", slug="proyek-data-kampus",
            category=Opportunity.Category.RESEARCH, organization="Lab Kampus",
            summary="Riset demonstrasi", description="Mencari anggota untuk mengolah data.",
            deadline=timezone.localdate() + timedelta(days=15), source_name="Lab", source_url="https://example.test/lab",
        )
        self.opportunity.skills.add(self.python, self.design)
        self.client.force_login(self.student)

    def test_recommendation_page_combines_project_and_opportunity_sections(self):
        response = self.client.get(reverse("recommendations"))
        self.assertEqual(response.status_code, 200)
        for heading in ["Rekomendasi untuk Kamu", "Calon Rekan Kolaborasi Komplementer", "Cakupan Keterampilan Anda", "Skill Potensial untuk Dikembangkan"]:
            self.assertContains(response, heading)
        self.assertContains(response, "Python")
        self.assertContains(response, "UI Design")
        self.assertEqual(response.context["skill_match_items"][0]["skill_match_pct"], 42)
        self.assertTrue(RecommendationEvent.objects.filter(user=self.student, target_kind=RecommendationEvent.TargetKind.OPPORTUNITY).exists())

    def test_recommendation_category_filter_uses_opportunity_category(self):
        response = self.client.get(reverse("recommendations"), {"category": "research"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["selected_category"], "research")
        self.assertEqual(len(response.context["recommendation_page"].object_list), 1)
        self.assertEqual(response.context["recommendation_page"].object_list[0]["category_label"], "Program Penelitian")

    def test_student_can_open_team_matching_for_public_project(self):
        project = Project.objects.create(owner=self.owner, title="Tim Publik", slug="tim-publik", status=Project.Status.ACTIVE, visibility=Project.Visibility.PUBLIC, max_members=4)
        ProjectMember.objects.create(project=project, user=self.owner, role=ProjectMember.Role.OWNER)
        ProjectSkillRequirement.objects.create(project=project, skill=self.python)
        response = self.client.get(reverse("team-matching", args=[project.slug]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Simulasi Peningkatan Cakupan Keahlian Tim")
        self.assertEqual(ModelRun.objects.filter(algorithm="Greedy complementary team matching").count(), 1)

    def test_team_matching_does_not_treat_pending_requests_as_active_skill_coverage(self):
        project = Project.objects.create(owner=self.owner, title="Tim Pending", slug="tim-pending", status=Project.Status.ACTIVE, visibility=Project.Visibility.PUBLIC, max_members=3)
        ProjectMember.objects.create(project=project, user=self.owner, role=ProjectMember.Role.OWNER)
        ProjectSkillRequirement.objects.create(project=project, skill=self.python)
        from apps.projects.models import CollaborationRequest
        CollaborationRequest.objects.create(project=project, requester=self.student)
        response = self.client.get(reverse("team-matching", args=[project.slug]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["result"]["pending_count"], 1)
        self.assertIn("Python", response.context["result"]["missing"])

    def test_student_cannot_open_private_project_team_matching(self):
        project = Project.objects.create(owner=self.owner, title="Tim Privat", slug="tim-privat", visibility=Project.Visibility.PRIVATE)
        response = self.client.get(reverse("team-matching", args=[project.slug]))
        self.assertEqual(response.status_code, 403)

    def test_recommendation_page_includes_project_recommendations_and_events(self):
        project = Project.objects.create(owner=self.owner, title="Tim Analitik", slug="tim-analitik", status=Project.Status.ACTIVE, max_members=4, description="Riset analisis data untuk kampus")
        ProjectMember.objects.create(project=project, user=self.owner, role=ProjectMember.Role.OWNER)
        ProjectSkillRequirement.objects.create(project=project, skill=self.design)
        response = self.client.get(reverse("recommendations"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Rekomendasi untuk Kamu")
        self.assertTrue(RecommendationEvent.objects.filter(user=self.student, target_kind=RecommendationEvent.TargetKind.PROJECT, target_id=project.pk).exists())
