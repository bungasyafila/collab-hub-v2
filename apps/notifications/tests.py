from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User
from .models import Notification


class NotificationPermissionTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", email="owner@example.test", password="safe-pass-123")
        self.other = User.objects.create_user(username="other", email="other@example.test", password="safe-pass-123")
        self.notification = Notification.objects.create(recipient=self.owner, kind=Notification.Kind.MESSAGE, message="Ada pesan baru.")

    def test_only_recipient_can_mark_notification_read(self):
        self.client.force_login(self.other)
        response = self.client.post(reverse("notification-read", args=[self.notification.pk]))
        self.assertEqual(response.status_code, 404)
        self.notification.refresh_from_db()
        self.assertIsNone(self.notification.read_at)

        self.client.force_login(self.owner)
        response = self.client.post(reverse("notification-read", args=[self.notification.pk]))
        self.assertRedirects(response, reverse("notifications"))
        self.notification.refresh_from_db()
        self.assertIsNotNone(self.notification.read_at)
