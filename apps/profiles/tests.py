from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User
from apps.profiles.models import PortfolioItem, Profile
from apps.skills.models import Skill, UserSkill


class ProfileFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="student", email="student@example.test", password="safe-pass-123")

    def test_people_search_shows_match_score_to_logged_in_users(self):
        self.user.field_of_study = "Informatika"
        self.user.save()
        skill = Skill.objects.create(name="Python")
        self.user.user_skills.create(skill=skill, proficiency=UserSkill.Proficiency.ADVANCED)
        candidate = User.objects.create_user(username="candidate", email="candidate@example.test", password="safe-pass-123", field_of_study="Informatika")
        candidate.user_skills.create(skill=skill, proficiency=UserSkill.Proficiency.EXPERT)
        self.client.force_login(self.user)
        response = self.client.get(reverse("people-search"))
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(next(person for person in response.context["page"] if person == candidate).match_score_pct)
        self.assertContains(response, "% cocok dengan profilmu")

    def test_edit_profile_updates_academic_fields_and_normalized_skills(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("profile-edit"), {
            "first_name": "Sita", "last_name": "Ayu", "institution": "Kampus", "field_of_study": "Data Science",
            "bio": "Suka riset.", "interests": "Data, Pendidikan", "location": "Malang", "visibility": Profile.Visibility.PUBLIC,
            "skill_names": "Python, data  analysis, PYTHON",
        })

        self.assertRedirects(response, reverse("profile"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Sita")
        self.assertEqual(set(self.user.user_skills.values_list("skill__normalized_name", flat=True)), {"python", "data analysis"})

    def test_user_cannot_delete_another_users_portfolio_item(self):
        other = User.objects.create_user(username="other", email="other@example.test", password="safe-pass-123")
        item = PortfolioItem.objects.create(user=other, title="Riset saya")
        self.client.force_login(self.user)

        response = self.client.post(reverse("portfolio-delete", args=[item.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(PortfolioItem.objects.filter(pk=item.pk).exists())

    def test_private_profile_is_hidden_from_other_users(self):
        self.user.profile.visibility = Profile.Visibility.PRIVATE
        self.user.profile.save()
        response = self.client.get(reverse("public-profile", args=[self.user.pk]))
        self.assertEqual(response.status_code, 403)
