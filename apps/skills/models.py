from django.conf import settings
from django.db import models


class Skill(models.Model):
    name = models.CharField(max_length=80, unique=True)
    normalized_name = models.CharField(max_length=80, unique=True, editable=False)
    category = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def save(self, *args, **kwargs):
        self.normalized_name = " ".join(self.name.casefold().split())
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class UserSkill(models.Model):
    class Proficiency(models.TextChoices):
        BEGINNER = "beginner", "Pemula"
        INTERMEDIATE = "intermediate", "Menengah"
        ADVANCED = "advanced", "Mahir"
        EXPERT = "expert", "Ahli"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="user_skills")
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="user_skills")
    proficiency = models.CharField(max_length=16, choices=Proficiency.choices, default=Proficiency.BEGINNER)
    evidence_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "skill"], name="unique_user_skill")]
        indexes = [models.Index(fields=["skill", "proficiency"])]

    def __str__(self):
        return f"{self.user} — {self.skill}"
