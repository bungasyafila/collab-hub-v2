from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.opportunities.models import Opportunity, OpportunityApplication
from apps.skills.models import Skill


class OpportunityFlowTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", email="owner@example.test", password="safe-pass-123")
        self.applicant = User.objects.create_user(username="applicant", email="applicant@example.test", password="safe-pass-123")
        self.skill = Skill.objects.create(name="Python")
        self.opportunity = Opportunity.objects.create(
            owner=self.owner, title="Riset Kampus", slug="riset-kampus", category=Opportunity.Category.RESEARCH,
            organization="Lab Kampus", summary="Riset data kampus.", description="Detail kegiatan riset.",
            deadline=timezone.localdate() + timedelta(days=30), source_name="Lab", source_url="https://example.test/riset",
        )
        self.opportunity.skills.add(self.skill)

    def test_search_filters_by_required_skill(self):
        response = self.client.get(reverse("opportunity-list"), {"skill": self.skill.pk})
        self.assertContains(response, "Riset Kampus")
        self.assertEqual(response.context["page"].paginator.count, 1)

    def test_grouped_research_filter_includes_legacy_research_category(self):
        response = self.client.get(reverse("opportunity-list"), {"category": "research_program"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Riset Kampus")
        self.assertEqual(response.context["page"].paginator.count, 1)

    def test_grouped_funding_filter_uses_explicit_category(self):
        funding = Opportunity.objects.create(
            title="Hibah Mahasiswa", slug="hibah-mahasiswa", category=Opportunity.Category.FUNDING,
            organization="Penyelenggara", summary="Dukungan riset.", description="Informasi hibah.",
            deadline=timezone.localdate() + timedelta(days=20), source_name="Penyelenggara",
            source_url="https://example.test/hibah",
        )
        response = self.client.get(reverse("opportunity-list"), {"category": "funding"})
        self.assertContains(response, funding.title)
        self.assertNotContains(response, self.opportunity.title)

    def test_logged_in_opportunity_results_show_profile_match_percentage(self):
        self.client.force_login(self.applicant)
        self.applicant.user_skills.create(skill=self.skill)
        response = self.client.get(reverse("opportunity-list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "% cocok")

    def test_owner_can_create_opportunity_and_set_skills(self):
        self.client.force_login(self.owner)
        research_skill = Skill.objects.create(name="Metodologi Riset")
        response = self.client.post(reverse("opportunity-create"), {
            "title": "Kompetisi Data", "category": Opportunity.Category.COMPETITION, "organization": "Komunitas",
            "location": "Daring", "summary": "Kompetisi data terbuka.", "description": "Ajang analisis data.",
            "eligibility": "Mahasiswa", "deadline": (timezone.localdate() + timedelta(days=14)).isoformat(),
            "source_name": "Penyelenggara", "source_url": "https://example.test/kompetisi", "status": Opportunity.Status.OPEN,
            "skills": [self.skill.pk, research_skill.pk],
        })
        created = Opportunity.objects.get(title="Kompetisi Data")
        self.assertRedirects(response, reverse("opportunity-detail", args=[created.slug]))
        self.assertSetEqual(set(created.skills.values_list("name", flat=True)), {"Python", "Metodologi Riset"})

    def test_application_owner_cannot_apply_and_duplicate_application_is_blocked(self):
        self.client.force_login(self.applicant)
        response = self.client.post(reverse("opportunity-detail", args=[self.opportunity.slug]), {"action": "apply", "message": "Saya tertarik."})
        self.assertRedirects(response, reverse("my-applications"))
        response = self.client.post(reverse("opportunity-detail", args=[self.opportunity.slug]), {"action": "apply", "message": "Lagi."})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(OpportunityApplication.objects.filter(opportunity=self.opportunity, applicant=self.applicant).count(), 1)

    def test_user_cannot_edit_another_users_opportunity(self):
        self.client.force_login(self.applicant)
        response = self.client.get(reverse("opportunity-edit", args=[self.opportunity.slug]))
        self.assertEqual(response.status_code, 403)
