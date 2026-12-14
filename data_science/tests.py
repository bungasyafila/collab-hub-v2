from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.analytics.models import ModelRun
from apps.opportunities.models import Opportunity, OpportunityApplication
from apps.profiles.models import Profile
from apps.projects.models import Project, ProjectMember, ProjectSkillRequirement
from apps.recommendations.models import RecommendationEvent, RecommendationFeedback
from apps.skills.models import Skill, UserSkill
from .clustering import build_student_clusters
from .evaluation import recommendation_evaluation
from .recommendation import collaborator_recommendations, opportunity_match, opportunity_recommendations, project_match, project_recommendations
from .skill_gap import skill_gap_summary
from .team_matching import team_match


class SkillGapTests(TestCase):
    def test_supply_demand_gap_uses_active_records_and_clear_ratio(self):
        supply = User.objects.create_user(username="supply", email="supply@example.test", password="pass")
        owner = User.objects.create_user(username="owner", email="owner@example.test", password="pass")
        skill = Skill.objects.create(name="Python")
        UserSkill.objects.create(user=supply, skill=skill)
        opportunity = Opportunity.objects.create(
            owner=owner, title="Riset", slug="riset", category=Opportunity.Category.RESEARCH,
            organization="Lab", summary="Riset data", description="Riset terbuka",
            deadline=timezone.localdate() + timedelta(days=7), source_name="Lab",
            source_url="https://example.test/riset",
        )
        opportunity.skills.add(skill)

        result = skill_gap_summary()
        row = next(item for item in result["rows"] if item["skill_id"] == skill.pk)
        self.assertEqual(row["supply"], 1)
        self.assertEqual(row["demand"], 1)
        self.assertEqual(row["gap"], 0)
        self.assertEqual(row["gap_ratio"], 0)

    def test_skill_gap_reports_unavailable_without_source_records(self):
        result = skill_gap_summary()
        self.assertFalse(result["available"])
        self.assertIn("belum tersedia", result["reason"])


class RecommendationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="learner", email="learner@example.test", password="pass", field_of_study="Data Science")
        self.owner = User.objects.create_user(username="owner", email="owner@example.test", password="pass")
        self.python = Skill.objects.create(name="Python")
        self.design = Skill.objects.create(name="UI Design")
        self.user.user_skills.create(skill=self.python, proficiency=UserSkill.Proficiency.ADVANCED)
        self.active = Opportunity.objects.create(
            owner=self.owner, title="Analisis Data", slug="analisis-data", category=Opportunity.Category.RESEARCH,
            organization="Lab Data", summary="Riset data dan model.", description="Mengolah data dengan Python.",
            deadline=timezone.localdate() + timedelta(days=14), source_name="Lab", source_url="https://example.test/data",
        )
        self.active.skills.add(self.python)
        Opportunity.objects.create(
            owner=self.owner, title="Peluang ditutup", slug="ditutup", category=Opportunity.Category.RESEARCH,
            organization="Lab", summary="Tutup", description="Sudah ditutup.",
            deadline=timezone.localdate() + timedelta(days=14), source_name="Lab", source_url="https://example.test/closed",
            status=Opportunity.Status.CLOSED,
        )
        OpportunityApplication.objects.create(opportunity=self.active, applicant=User.objects.create_user(username="other", email="other@example.test", password="pass"))

    def test_opportunity_recommendation_uses_profile_and_excludes_closed_items(self):
        result = opportunity_recommendations(self.user)
        self.assertTrue(result["available"])
        self.assertEqual([row["opportunity"] for row in result["items"]], [self.active])
        self.assertEqual(result["items"][0]["matched_skills"], ["Python"])
        self.assertIn("kepemilikan skill", result["reason"])
        self.assertLessEqual(result["items"][0]["score"], 1)

    def test_opportunity_match_uses_skill_ownership_without_proficiency_levels(self):
        requirement = self.active.opportunityskillrequirement_set.get(skill=self.python)
        requirement.minimum_proficiency = UserSkill.Proficiency.EXPERT
        requirement.save(update_fields=["minimum_proficiency"])
        self.user.user_skills.filter(skill=self.python).update(proficiency=UserSkill.Proficiency.BEGINNER)

        result = opportunity_match(self.user, self.active)

        self.assertEqual(result["matched_skills"], ["Python"])
        self.assertEqual(result["missing_skills"], [])
        self.assertEqual(result["skill_match"], 1.0)
        self.assertEqual(result["score_pct"], 80.0)

    def test_opportunity_ranking_uses_bio_similarity_to_opportunity_description(self):
        self.user.profile.bio = "Saya meneliti machine learning untuk analisis data pendidikan."
        self.user.profile.save(update_fields=["bio"])
        self.active.summary = "Riset machine learning untuk pendidikan."
        self.active.description = "Analisis data pendidikan menggunakan machine learning."
        self.active.save(update_fields=["summary", "description"])
        unrelated = Opportunity.objects.create(
            owner=self.owner, title="Pameran Seni", slug="pameran-seni", category=Opportunity.Category.RESEARCH,
            organization="Galeri", summary="Seni klasik dan pameran patung.", description="Kajian sejarah seni rupa.",
            deadline=self.active.deadline, source_name="Galeri", source_url="https://example.test/seni",
        )
        unrelated.skills.add(self.python)

        result = opportunity_recommendations(self.user)

        self.assertEqual(result["items"][0]["opportunity"], self.active)
        self.assertGreater(result["items"][0]["score"], result["items"][1]["score"])
        self.assertIn("bio", result["reason"].casefold())

    def test_project_profile_match_uses_skill_ownership_only(self):
        owner = User.objects.create_user(username="skill-project-owner", email="skill-project-owner@example.test", password="pass")
        project = Project.objects.create(owner=owner, title="Unrelated title", slug="unrelated-title")
        ProjectSkillRequirement.objects.create(project=project, skill=self.python)

        self.user.user_skills.filter(skill=self.python).update(proficiency=UserSkill.Proficiency.BEGINNER)
        beginner_score = project_match(self.user, project)["score_pct"]
        project.title = "A different title with no textual overlap"
        project.description = "A different description"
        project.save(update_fields=["title", "description"])
        self.user.user_skills.filter(skill=self.python).update(proficiency=UserSkill.Proficiency.EXPERT)
        expert_score = project_match(self.user, project)["score_pct"]

        self.assertEqual(beginner_score, 100.0)
        self.assertEqual(expert_score, beginner_score)

    def test_cold_start_returns_guidance_instead_of_fake_scores(self):
        new_user = User.objects.create_user(username="new", email="new@example.test", password="pass")
        result = opportunity_recommendations(new_user)
        self.assertFalse(result["available"])
        self.assertEqual(result["items"], [])

    def test_collaborator_recommendation_excludes_private_and_unavailable_profiles(self):
        candidate = User.objects.create_user(username="designer", email="designer@example.test", password="pass", field_of_study="Design")
        candidate.user_skills.create(skill=self.design)
        private = User.objects.create_user(username="private", email="private@example.test", password="pass")
        private.profile.visibility = Profile.Visibility.PRIVATE
        private.profile.save()
        unavailable = User.objects.create_user(username="busy", email="busy@example.test", password="pass")
        unavailable.profile.is_available = False
        unavailable.profile.save()

        result = collaborator_recommendations(self.user)
        self.assertTrue(result["available"])
        self.assertEqual([row["user"] for row in result["items"]], [candidate])
        self.assertEqual(result["items"][0]["complementary_skills"], ["UI Design"])

    def test_collaborator_ranking_uses_similarity_between_profile_bios(self):
        self.user.profile.bio = "Saya meneliti machine learning untuk analisis data pendidikan."
        self.user.profile.save(update_fields=["bio"])
        relevant = User.objects.create_user(username="relevant-peer", email="relevant-peer@example.test", password="pass")
        relevant.profile.bio = "Saya tertarik pada machine learning dan analisis data pendidikan."
        relevant.profile.save(update_fields=["bio"])
        relevant.user_skills.create(skill=self.design)
        unrelated = User.objects.create_user(username="unrelated-peer", email="unrelated-peer@example.test", password="pass")
        unrelated.profile.bio = "Saya menekuni seni patung, seni klasik, dan sejarah galeri."
        unrelated.profile.save(update_fields=["bio"])
        unrelated.user_skills.create(skill=self.design)

        result = collaborator_recommendations(self.user)

        self.assertEqual(result["items"][0]["user"], relevant)
        self.assertGreater(result["items"][0]["score"], result["items"][1]["score"])

    def test_project_recommendations_rank_a_candidate_who_fills_a_team_skill_gap(self):
        owner = User.objects.create_user(username="project-owner", email="project-owner@example.test", password="pass", field_of_study="Informatika")
        project = Project.objects.create(owner=owner, title="Analisis data pendidikan", slug="analisis-data-pendidikan", description="Riset analisis data pendidikan", status=Project.Status.ACTIVE, max_members=3)
        ProjectMember.objects.create(project=project, user=owner, role=ProjectMember.Role.OWNER)
        ProjectSkillRequirement.objects.create(project=project, skill=self.python)
        ProjectSkillRequirement.objects.create(project=project, skill=self.design)
        owner.user_skills.create(skill=self.python, proficiency=UserSkill.Proficiency.ADVANCED)
        self.user.user_skills.create(skill=self.design, proficiency=UserSkill.Proficiency.ADVANCED)
        result = project_recommendations(self.user)
        self.assertTrue(result["available"])
        self.assertEqual(result["items"][0]["project"], project)
        self.assertEqual(result["items"][0]["team_missing"], ["UI Design"])
        self.assertEqual(result["items"][0]["contributes"], ["UI Design"])

    def test_team_fit_changes_when_a_candidate_supplies_missing_required_skill(self):
        owner = User.objects.create_user(username="team-owner", email="team-owner@example.test", password="pass")
        project = Project.objects.create(owner=owner, title="Riset", slug="riset", max_members=4)
        ProjectMember.objects.create(project=project, user=owner, role=ProjectMember.Role.OWNER)
        ProjectSkillRequirement.objects.create(project=project, skill=self.python)
        ProjectSkillRequirement.objects.create(project=project, skill=self.design)
        before = project_match(self.user, project)
        self.user.user_skills.create(skill=self.design, proficiency=UserSkill.Proficiency.EXPERT)
        after = project_match(self.user, project)
        self.assertGreater(after["team_score_pct"], before["team_score_pct"])
        self.assertEqual(after["team_coverage_after_pct"], 100.0, after)


class TeamMatchingTests(TestCase):
    def test_greedy_matching_prioritizes_uncovered_skills_without_auto_joining(self):
        owner = User.objects.create_user(username="owner", email="owner@example.test", password="pass")
        python_candidate = User.objects.create_user(username="python", email="python@example.test", password="pass")
        design_candidate = User.objects.create_user(username="design", email="design@example.test", password="pass")
        python = Skill.objects.create(name="Python")
        design = Skill.objects.create(name="UI Design")
        project = Project.objects.create(owner=owner, title="Aplikasi", slug="aplikasi", max_members=3)
        ProjectMember.objects.create(project=project, user=owner, role=ProjectMember.Role.OWNER)
        ProjectSkillRequirement.objects.create(project=project, skill=python)
        ProjectSkillRequirement.objects.create(project=project, skill=design)
        UserSkill.objects.create(user=python_candidate, skill=python, proficiency=UserSkill.Proficiency.EXPERT)
        UserSkill.objects.create(user=design_candidate, skill=design, proficiency=UserSkill.Proficiency.ADVANCED)

        result = team_match(project, actor=owner)
        self.assertTrue(result["available"])
        self.assertEqual(result["coverage_pct"], 100)
        self.assertEqual({item["user"] for item in result["candidates"]}, {python_candidate, design_candidate})
        self.assertFalse(ProjectMember.objects.filter(project=project, user=python_candidate).exists())

    def test_team_matching_explains_empty_requirements(self):
        owner = User.objects.create_user(username="owner", email="owner@example.test", password="pass")
        project = Project.objects.create(owner=owner, title="Kosong", slug="kosong")
        result = team_match(project, actor=owner)
        self.assertFalse(result["available"])
        self.assertIn("Tambahkan", result["reason"])


class ClusteringTests(TestCase):
    def test_clustering_ignores_proficiency_when_skill_ownership_is_identical(self):
        skill = Skill.objects.create(name="Python")
        levels = [
            UserSkill.Proficiency.BEGINNER,
            UserSkill.Proficiency.INTERMEDIATE,
            UserSkill.Proficiency.ADVANCED,
            UserSkill.Proficiency.EXPERT,
            UserSkill.Proficiency.BEGINNER,
            UserSkill.Proficiency.EXPERT,
        ]
        for index, level in enumerate(levels):
            user = User.objects.create_user(username=f"same-skill-{index}", email=f"same-skill-{index}@example.test", password="pass")
            UserSkill.objects.create(user=user, skill=skill, proficiency=level)

        result = build_student_clusters(minimum_users=6)

        self.assertEqual(result["status"], "insufficient_data")
        self.assertEqual(result["users"], 6)
        self.assertEqual(ModelRun.objects.get().feature_version, "skills-ownership-v2")

    def test_clustering_reports_insufficient_data_without_fabricating_clusters(self):
        result = build_student_clusters(minimum_users=6)
        self.assertEqual(result["status"], "insufficient_data")
        self.assertEqual(result["clusters"], [])
        self.assertEqual(ModelRun.objects.count(), 1)

    def test_clustering_profiles_actual_skill_groups_when_data_is_sufficient(self):
        groups = [("python", "Python", 0), ("design", "Design", 1), ("research", "Research", 2)]
        skills = [Skill.objects.create(name=name) for name in ["Python", "UI Design", "Research"]]
        for username, skill_index in [("py-a", 0), ("py-b", 0), ("design-a", 1), ("design-b", 1), ("research-a", 2), ("research-b", 2)]:
            user = User.objects.create_user(username=username, email=f"{username}@example.test", password="pass")
            UserSkill.objects.create(user=user, skill=skills[skill_index], proficiency=UserSkill.Proficiency.ADVANCED)
        lecturer = User.objects.create_user(username="lecturer", email="lecturer@example.test", password="pass", role=User.Role.LECTURER)
        UserSkill.objects.create(user=lecturer, skill=skills[0], proficiency=UserSkill.Proficiency.EXPERT)

        result = build_student_clusters(minimum_users=6)
        self.assertEqual(result["status"], "succeeded")
        self.assertEqual(result["n_clusters"], 3)
        self.assertGreaterEqual(result["silhouette_score"], -1)
        self.assertLessEqual(result["n_clusters"], 3)
        self.assertEqual(sum(item["members"] for item in result["clusters"]), 6)
        self.assertEqual(len(result["scatter_points"]), 6)
        self.assertEqual(result["users"], 6)
        model_run = ModelRun.objects.get()
        self.assertEqual(len(model_run.metrics["scatter_points"]), 6)
        self.assertEqual(model_run.parameters["max_clusters"], 3)
        self.assertTrue(all(candidate["k"] <= 3 for candidate in result["candidate_scores"]))
        self.assertEqual(ModelRun.objects.count(), 1)


class EvaluationTests(TestCase):
    def test_metrics_wait_for_explicit_feedback_minimum(self):
        user = User.objects.create_user(username="reviewer", email="reviewer@example.test", password="pass")
        event = RecommendationEvent.objects.create(user=user, target_kind=RecommendationEvent.TargetKind.OPPORTUNITY, target_id=1, target_label="Peluang", target_url="/opportunities/test/", rank=1, score=0.75)
        RecommendationFeedback.objects.create(user=user, target_kind=event.target_kind, target_id=event.target_id, is_relevant=True)
        result = recommendation_evaluation(minimum_feedback=10)
        self.assertFalse(result["available"])
        self.assertEqual(result["status"], "insufficient_feedback")
