from django.conf import settings
from django.db import models


class Profile(models.Model):
    class Visibility(models.TextChoices):
        PUBLIC = "public", "Publik"
        MEMBERS = "members", "Anggota"
        PRIVATE = "private", "Pribadi"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    bio = models.CharField(max_length=500, blank=True)
    interests = models.CharField(max_length=500, blank=True, help_text="Pisahkan minat dengan koma.")
    location = models.CharField(max_length=120, blank=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True)
    visibility = models.CharField(max_length=12, choices=Visibility.choices, default=Visibility.PUBLIC)
    is_available = models.BooleanField(default=True, help_text="Boleh ditampilkan sebagai kandidat kolaborasi.")
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profil {self.user}"


class PortfolioItem(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="portfolio_items")
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    role = models.CharField(max_length=100, blank=True)
    url = models.URLField(blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class Achievement(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="achievements")
    title = models.CharField(max_length=160)
    issuer = models.CharField(max_length=160, blank=True)
    awarded_on = models.DateField(null=True, blank=True)
    proof_url = models.URLField(blank=True)

    class Meta:
        ordering = ["-awarded_on", "title"]

    def __str__(self):
        return self.title
