from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.skills.models import Skill


class Opportunity(models.Model):
    class Category(models.TextChoices):
        COMPETITION = "competition", "Kompetisi"
        SCHOLARSHIP = "scholarship", "Beasiswa"
        INTERNSHIP = "internship", "Magang"
        RESEARCH = "research", "Riset"
        FUNDING = "funding", "Hibah & Pendanaan"
        RESEARCH_PROGRAM = "research_program", "Program Penelitian"
        CONFERENCE = "conference", "Konferensi"
        DEVELOPMENT = "development", "Program Pengembangan"
        EXCHANGE = "exchange", "Pertukaran"
        OTHER = "other", "Lainnya"

    class Status(models.TextChoices):
        OPEN = "open", "Pendaftaran dibuka"
        CLOSED = "closed", "Ditutup"
        ARCHIVED = "archived", "Diarsipkan"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="opportunities")
    title = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, unique=True)
    category = models.CharField(max_length=20, choices=Category.choices)
    organization = models.CharField(max_length=180)
    location = models.CharField(max_length=160, blank=True)
    summary = models.CharField(max_length=300)
    description = models.TextField()
    eligibility = models.CharField(max_length=400, blank=True, help_text="Persyaratan peserta, pisahkan dengan koma.")
    benefits = models.TextField(blank=True, help_text="Benefit program atau dukungan yang disebutkan penyelenggara.")
    funding_amount = models.CharField(max_length=120, blank=True, help_text="Nominal atau rentang pendanaan jika tercantum resmi.")
    skills = models.ManyToManyField(Skill, through="OpportunitySkillRequirement", related_name="opportunities", blank=True)
    deadline = models.DateField()
    source_name = models.CharField(max_length=180)
    source_url = models.URLField()
    checked_at = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["deadline", "-created_at"]
        indexes = [models.Index(fields=["status", "deadline"]), models.Index(fields=["category", "status"])]

    def clean(self):
        if self.status == self.Status.OPEN and self.deadline < timezone.localdate():
            raise ValidationError({"deadline": "Peluang yang dibuka harus memiliki tenggat hari ini atau setelahnya."})

    def __str__(self):
        return self.title


class OpportunitySkillRequirement(models.Model):
    opportunity = models.ForeignKey(Opportunity, on_delete=models.CASCADE)
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE)
    is_required = models.BooleanField(default=True)
    minimum_proficiency = models.CharField(max_length=16, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["opportunity", "skill"], name="unique_opportunity_skill")]


class OpportunityApplication(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Menunggu"
        ACCEPTED = "accepted", "Diterima"
        REJECTED = "rejected", "Ditolak"
        WITHDRAWN = "withdrawn", "Dibatalkan"

    opportunity = models.ForeignKey(Opportunity, on_delete=models.CASCADE, related_name="applications")
    applicant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="opportunity_applications")
    message = models.CharField(max_length=1200, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["opportunity", "applicant"], name="unique_opportunity_application")]
        indexes = [models.Index(fields=["opportunity", "status"]), models.Index(fields=["applicant", "status"])]

    def __str__(self):
        return f"{self.applicant} → {self.opportunity}"
