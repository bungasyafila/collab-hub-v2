from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class RecommendationEvent(models.Model):
    class TargetKind(models.TextChoices):
        OPPORTUNITY = "opportunity", "Peluang"
        PROJECT = "project", "Proyek"
        PERSON = "person", "Orang"

    class Outcome(models.TextChoices):
        DISPLAYED = "displayed", "Ditampilkan"
        CLICKED = "clicked", "Dibuka"
        SAVED = "saved", "Disimpan"
        APPLIED = "applied", "Dilamar"
        REQUESTED = "requested", "Diminta bergabung"
        IGNORED = "ignored", "Diabaikan"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="recommendation_events")
    target_kind = models.CharField(max_length=16, choices=TargetKind.choices)
    target_id = models.PositiveBigIntegerField()
    target_label = models.CharField(max_length=200)
    target_url = models.CharField(max_length=300)
    rank = models.PositiveSmallIntegerField()
    score = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(1)])
    reasons = models.JSONField(default=list)
    feature_version = models.CharField(max_length=40, default="content-v1")
    outcome = models.CharField(max_length=12, choices=Outcome.choices, default=Outcome.DISPLAYED)
    created_at = models.DateTimeField(auto_now_add=True)
    interacted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "rank"]
        indexes = [models.Index(fields=["user", "created_at"]), models.Index(fields=["target_kind", "outcome"])]


class RecommendationFeedback(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="recommendation_feedback")
    target_kind = models.CharField(max_length=16, choices=RecommendationEvent.TargetKind.choices)
    target_id = models.PositiveBigIntegerField()
    is_relevant = models.BooleanField()
    comment = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
