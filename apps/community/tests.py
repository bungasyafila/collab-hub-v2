from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User
from apps.notifications.models import Notification
from .models import Comment, Post, Reaction


class CommunityFlowTests(TestCase):
    def setUp(self):
        self.author = User.objects.create_user(username="author", email="author@example.test", password="safe-pass-123")
        self.member = User.objects.create_user(username="member", email="member@example.test", password="safe-pass-123")
        self.post = Post.objects.create(author=self.author, content="Mencari rekan untuk riset.")

    def test_community_shows_trending_skills_from_profile_and_project_data(self):
        from apps.projects.models import Project, ProjectSkillRequirement
        from apps.skills.models import Skill
        skill = Skill.objects.create(name="Python")
        self.member.user_skills.create(skill=skill)
        project = Project.objects.create(owner=self.author, title="Analisis", slug="analisis", status=Project.Status.ACTIVE)
        ProjectSkillRequirement.objects.create(project=project, skill=skill)
        response = self.client.get(reverse("community-feed"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Komunitas Kampus")
        self.assertContains(response, "Diskusi Terbaru")
        self.assertContains(response, "Trending Skills")
        self.assertNotContains(response, "Kolokium")
        self.assertEqual(response.context["trending_skills"]["common"][0]["supply"], 1)
        self.assertEqual(response.context["trending_skills"]["demanded"][0]["project_demand"], 1)
        self.assertEqual(response.context["trending_chart_data"]["demanded"][0], {"skill": "Python", "skill_id": skill.pk, "value": 1})
        self.assertContains(response, 'id="trending-demand-chart"')
        self.assertContains(response, "Belum ada skill yang kekurangan pasokan")

    def test_skill_gap_chart_data_compares_project_demand_with_user_supply(self):
        from apps.projects.models import Project, ProjectSkillRequirement
        from apps.skills.models import Skill
        skill = Skill.objects.create(name="Machine Learning")
        self.member.user_skills.create(skill=skill)
        for index in range(3):
            project = Project.objects.create(owner=self.author, title=f"Model {index}", slug=f"model-{index}", status=Project.Status.ACTIVE)
            ProjectSkillRequirement.objects.create(project=project, skill=skill)

        response = self.client.get(reverse("community-feed"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["trending_chart_data"]["gaps"], [{"skill": "Machine Learning", "skill_id": skill.pk, "demand": 3, "supply": 1, "gap": 2}])
        self.assertContains(response, 'id="trending-gap-chart"')

    def test_member_can_comment_and_author_receives_notification(self):
        self.client.force_login(self.member)
        response = self.client.post(reverse("comment-create", args=[self.post.pk]), {"content": "Saya tertarik."})
        self.assertRedirects(response, reverse("post-detail", args=[self.post.pk]))
        self.assertTrue(Comment.objects.filter(post=self.post, author=self.member, content="Saya tertarik.").exists())
        self.assertTrue(Notification.objects.filter(recipient=self.author, kind=Notification.Kind.POST_COMMENT).exists())

    def test_member_can_toggle_post_reaction(self):
        self.client.force_login(self.member)
        self.client.post(reverse("post-react", args=[self.post.pk]), {"next": reverse("post-detail", args=[self.post.pk])})
        self.assertTrue(Reaction.objects.filter(post=self.post, user=self.member).exists())
        self.client.post(reverse("post-react", args=[self.post.pk]), {"next": reverse("post-detail", args=[self.post.pk])})
        self.assertFalse(Reaction.objects.filter(post=self.post, user=self.member).exists())

    def test_member_cannot_edit_or_delete_another_users_post(self):
        self.client.force_login(self.member)
        edit = self.client.get(reverse("post-edit", args=[self.post.pk]))
        delete = self.client.post(reverse("post-delete", args=[self.post.pk]))
        self.assertEqual(edit.status_code, 403)
        self.assertEqual(delete.status_code, 403)
        self.assertTrue(Post.objects.filter(pk=self.post.pk).exists())

    def test_feed_and_detail_render(self):
        self.assertEqual(self.client.get(reverse("community-feed")).status_code, 200)
        self.assertEqual(self.client.get(reverse("post-detail", args=[self.post.pk])).status_code, 200)
