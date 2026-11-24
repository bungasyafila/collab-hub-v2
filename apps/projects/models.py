from django.conf import settings
from django.db import models
from django.utils.text import slugify

from apps.skills.models import Skill


class Project(models.Model):
    class Status(models.TextChoices):
        PLANNING = "planning", "Perencanaan"
        ACTIVE = "active", "Aktif"
        COMPLETED = "completed", "Selesai"
        ARCHIVED = "archived", "Diarsipkan"

    class Visibility(models.TextChoices):
        PUBLIC = "public", "Publik"
        PRIVATE = "private", "Privat"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="owned_projects")
    title = models.CharField(max_length=180)
    slug = models.SlugField(max_length=210, unique=True)
    category = models.CharField(max_length=80, blank=True)
    description = models.TextField(blank=True)
    team_needs = models.TextField(blank=True, help_text="Jelaskan peran, kontribusi, atau jumlah anggota tambahan yang diharapkan.")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PLANNING)
    visibility = models.CharField(max_length=8, choices=Visibility.choices, default=Visibility.PUBLIC)
    max_members = models.PositiveSmallIntegerField(null=True, blank=True)
    deadline = models.DateField(null=True, blank=True)
    funding_opportunity = models.ForeignKey(
        "opportunities.Opportunity", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="funded_projects", verbose_name="Peluang Akademik sumber pendanaan",
    )
    skills = models.ManyToManyField(Skill, through="ProjectSkillRequirement", related_name="projects", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        indexes = [models.Index(fields=["visibility", "status"])]

    def __str__(self):
        return self.title


class ProjectMember(models.Model):
    class Role(models.TextChoices):
        OWNER = "owner", "Pemilik"
        MEMBER = "member", "Anggota"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="project_memberships")
    role = models.CharField(max_length=8, choices=Role.choices, default=Role.MEMBER)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["project", "user"], name="unique_project_member")]


class ProjectSkillRequirement(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="skill_requirements")
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="project_requirements")
    is_required = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["project", "skill"], name="unique_project_skill")]


class CollaborationRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Menunggu"
        ACCEPTED = "accepted", "Diterima"
        REJECTED = "rejected", "Ditolak"
        CANCELLED = "cancelled", "Dibatalkan"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="join_requests")
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="collaboration_requests")
    message = models.CharField(max_length=1200, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["project", "requester"], name="unique_project_requester")]
        indexes = [models.Index(fields=["project", "status"]), models.Index(fields=["requester", "status"])]


class Task(models.Model):
    class Status(models.TextChoices):
        TODO = "todo", "Belum dimulai"
        IN_PROGRESS = "in_progress", "Sedang dikerjakan"
        DONE = "done", "Selesai"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="tasks")
    title = models.CharField(max_length=180)
    description = models.CharField(max_length=800, blank=True)
    assignee = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="assigned_tasks")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.TODO)
    due_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["status", "due_date", "created_at"]
