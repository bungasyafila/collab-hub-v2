from django.conf import settings
from django.core.validators import MinLengthValidator
from django.db import models


class Post(models.Model):
    class Type(models.TextChoices):
        GENERAL = "general", "Diskusi"
        SHOWCASE = "showcase", "Karya"
        TEAM = "team", "Mencari tim"
        RESEARCH = "research", "Riset"
        PROJECT = "project", "Pembaruan proyek"

    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="community_posts")
    post_type = models.CharField(max_length=12, choices=Type.choices, default=Type.GENERAL)
    content = models.CharField(max_length=5000, validators=[MinLengthValidator(1)])
    image = models.ImageField(upload_to="community/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["created_at", "id"]), models.Index(fields=["author", "created_at"])]

    def __str__(self):
        return f"{self.get_post_type_display()} oleh {self.author}"


class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="community_comments")
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE, related_name="replies")
    content = models.CharField(max_length=2000, validators=[MinLengthValidator(1)])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [models.Index(fields=["post", "created_at"])]


class Reaction(models.Model):
    class Kind(models.TextChoices):
        LIKE = "like", "Suka"
        SUPPORT = "support", "Dukungan"

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="reactions")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="post_reactions")
    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.LIKE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["post", "user", "kind"], name="unique_post_reaction")]
