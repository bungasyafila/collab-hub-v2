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

    def test_recommendation_page_separates_all_four_skill_and_matching_sections(self):
        response = self.client.get(reverse("recommendations"))
        self.assertEqual(response.status_code, 200)
        for heading in ["OPPORTUNITY MATCHING", "TEAM MATCHING", "SKILL MATCHING", "SKILL GAP ANALYSIS"]:
            self.assertContains(response, heading)
        self.assertContains(response, "Python")
        self.assertContains(response, "UI Design")
        self.assertEqual(response.context["skill_match_items"][0]["skill_match_pct"], 50)
        self.assertTrue(RecommendationEvent.objects.filter(user=self.student, target_kind=RecommendationEvent.TargetKind.OPPORTUNITY).exists())

    def test_student_can_open_team_matching_for_public_project(self):
        project = Project.objects.create(owner=self.owner, title="Tim Publik", slug="tim-publik", status=Project.Status.ACTIVE, visibility=Project.Visibility.PUBLIC, max_members=4)
        ProjectMember.objects.create(project=project, user=self.owner, role=ProjectMember.Role.OWNER)
        ProjectSkillRequirement.objects.create(project=project, skill=self.python)
        response = self.client.get(reverse("team-matching", args=[project.slug]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Komposisi skill tim")
        self.assertEqual(ModelRun.objects.filter(algorithm="Greedy complementary team matching").count(), 1)

    def test_student_cannot_open_private_project_team_matching(self):
        project = Project.objects.create(owner=self.owner, title="Tim Privat", slug="tim-privat", visibility=Project.Visibility.PRIVATE)
        response = self.client.get(reverse("team-matching", args=[project.slug]))
        self.assertEqual(response.status_code, 403)
