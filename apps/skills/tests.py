from django.core.management import call_command
from django.test import TestCase

from apps.accounts.models import User
from apps.skills.models import Skill


class DataScienceSkillSeedTests(TestCase):
    def test_seed_is_idempotent_and_preserves_existing_skill_relations(self):
        user = User.objects.create_user(username="skill-user", password="safe-pass-123")
        skill = Skill.objects.create(name="python", category="Legacy")
        user_skill = user.user_skills.create(skill=skill)

        call_command("seed_data_science_skills", verbosity=0)
        count_after_first_run = Skill.objects.count()
        call_command("seed_data_science_skills", verbosity=0)

        skill.refresh_from_db()
        self.assertEqual(Skill.objects.count(), count_after_first_run)
        self.assertEqual(skill.category, "Programming & Databases")
        self.assertTrue(user.user_skills.filter(pk=user_skill.pk, skill=skill).exists())
