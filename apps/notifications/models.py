from django.conf import settings
from django.db import models
from django.utils import timezone


class Notification(models.Model):
    class Kind(models.TextChoices):
        PROJECT_REQUEST = "project_request", "Permintaan proyek"
        PROJECT_ACCEPTED = "project_accepted", "Permintaan diterima"
        POST_COMMENT = "post_comment", "Komentar komunitas"
        POST_REACTION = "post_reaction", "Reaksi komunitas"
        MESSAGE = "message", "Pesan baru"
        APPLICATION = "application", "Lamaran peluang"
        APPLICATION_UPDATED = "application_updated", "Status lamaran"

    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="triggered_notifications")
    kind = models.CharField(max_length=24, choices=Kind.choices)
    message = models.CharField(max_length=300)
    url = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["recipient", "created_at"]), models.Index(fields=["recipient", "read_at"])]

    @property
    def is_read(self):
        return self.read_at is not None

    def mark_read(self):
        if self.read_at is None:
            self.read_at = timezone.now()
            self.save(update_fields=["read_at"])
