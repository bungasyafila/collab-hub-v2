from django.conf import settings
from django.db import models


class ImportBatch(models.Model):
    class Target(models.TextChoices):
        SKILLS = "skills", "Taksonomi skill"
        OPPORTUNITIES = "opportunities", "Peluang"

    class Status(models.TextChoices):
        PREVIEW = "preview", "Menunggu konfirmasi"
        COMPLETED = "completed", "Selesai"
        FAILED = "failed", "Gagal"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="data_imports")
    source_filename = models.CharField(max_length=255)
    target = models.CharField(max_length=24, choices=Target.choices)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PREVIEW)
    input_rows = models.PositiveIntegerField(default=0)
    accepted_rows = models.PositiveIntegerField(default=0)
    rejected_rows = models.PositiveIntegerField(default=0)
    preview = models.JSONField(default=list, blank=True)
    staged_rows = models.JSONField(default=list, blank=True)
    errors = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]


class PipelineRun(models.Model):
    class Status(models.TextChoices):
        RUNNING = "running", "Berjalan"
        SUCCEEDED = "succeeded", "Berhasil"
        FAILED = "failed", "Gagal"

    name = models.CharField(max_length=100)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.RUNNING)
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    input_rows = models.PositiveIntegerField(default=0)
    output_rows = models.PositiveIntegerField(default=0)
    rejected_rows = models.PositiveIntegerField(default=0)
    error_message = models.CharField(max_length=1000, blank=True)
    metrics = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-started_at"]

    @property
    def duration_seconds(self):
        if not self.ended_at:
            return None
        return max(0, (self.ended_at - self.started_at).total_seconds())


class DataQualityResult(models.Model):
    run = models.ForeignKey(PipelineRun, on_delete=models.CASCADE, related_name="quality_results")
    dataset = models.CharField(max_length=80)
    record_count = models.PositiveIntegerField(default=0)
    score = models.FloatField(default=0)
    metrics = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["dataset"]
        constraints = [models.UniqueConstraint(fields=["run", "dataset"], name="unique_run_quality_dataset")]
