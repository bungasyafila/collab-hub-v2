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
