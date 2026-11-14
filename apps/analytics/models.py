from django.conf import settings
from django.db import models


class ModelRun(models.Model):
    class Status(models.TextChoices):
        SUCCEEDED = "succeeded", "Berhasil"
        INSUFFICIENT_DATA = "insufficient_data", "Data belum cukup"
        FAILED = "failed", "Gagal"

    algorithm = models.CharField(max_length=80)
    feature_version = models.CharField(max_length=40)
    status = models.CharField(max_length=24, choices=Status.choices)
    parameters = models.JSONField(default=dict)
    metrics = models.JSONField(default=dict)
    feature_summary = models.JSONField(default=dict)
    executed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="analytics_model_runs")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
