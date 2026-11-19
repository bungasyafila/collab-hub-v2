from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User
from apps.notifications.models import Notification
from .models import Conversation, ConversationMember, Message


class MessagingFlowTests(TestCase):
    def setUp(self):
        self.sender = User.objects.create_user(username="sender", email="sender@example.test", password="safe-pass-123")
        self.recipient = User.objects.create_user(username="recipient", email="recipient@example.test", password="safe-pass-123")
        self.stranger = User.objects.create_user(username="stranger", email="stranger@example.test", password="safe-pass-123")
        self.conversation = Conversation.objects.create(direct_key=":".join(str(pk) for pk in sorted((self.sender.pk, self.recipient.pk))))
        ConversationMember.objects.create(conversation=self.conversation, user=self.sender)
        ConversationMember.objects.create(conversation=self.conversation, user=self.recipient)

    def test_starting_existing_direct_conversation_does_not_duplicate(self):
        self.client.force_login(self.sender)
        response = self.client.post(reverse("message-start"), {"user_id": self.recipient.pk})
        self.assertRedirects(response, reverse("conversation-detail", args=[self.conversation.pk]))
        self.assertEqual(Conversation.objects.count(), 1)

    def test_inbox_and_conversation_pages_render(self):
        self.client.force_login(self.sender)
        inbox_response = self.client.get(reverse("inbox"))
        detail_response = self.client.get(reverse("conversation-detail", args=[self.conversation.pk]))
        self.assertEqual(inbox_response.status_code, 200)
        self.assertContains(inbox_response, "inbox-container")
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, "conversation-container")

    def test_direct_conversation_pair_has_unique_database_key(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Conversation.objects.create(direct_key=self.conversation.direct_key)

    def test_only_members_can_read_and_send_messages(self):
        self.client.force_login(self.stranger)
        response = self.client.get(reverse("conversation-detail", args=[self.conversation.pk]))
        self.assertEqual(response.status_code, 403)
        self.client.force_login(self.sender)
        response = self.client.post(reverse("conversation-detail", args=[self.conversation.pk]), {"content": "Halo!"})
        self.assertRedirects(response, reverse("conversation-detail", args=[self.conversation.pk]))
        self.assertTrue(Message.objects.filter(conversation=self.conversation, sender=self.sender, content="Halo!").exists())
        self.assertTrue(Notification.objects.filter(recipient=self.recipient, kind=Notification.Kind.MESSAGE).exists())

    def test_group_conversation_creation_includes_creator_and_selected_members(self):
        third = User.objects.create_user(username="third", email="third@example.test", password="safe-pass-123")
        self.client.force_login(self.sender)
        response = self.client.post(reverse("group-conversation-create"), {"title": "Tim riset", "members": [self.recipient.pk, third.pk]})
        conversation = Conversation.objects.get(title="Tim riset")
        self.assertRedirects(response, reverse("conversation-detail", args=[conversation.pk]))
        self.assertTrue(conversation.is_group)
        self.assertSetEqual(set(conversation.memberships.values_list("user_id", flat=True)), {self.sender.pk, self.recipient.pk, third.pk})
