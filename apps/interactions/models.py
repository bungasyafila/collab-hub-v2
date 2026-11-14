from django.conf import settings
from django.db import models

from apps.opportunities.models import Opportunity


class SavedOpportunity(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_opportunities")
    opportunity = models.ForeignKey(Opportunity, on_delete=models.CASCADE, related_name="saved_by")
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-saved_at"]
        constraints = [models.UniqueConstraint(fields=["user", "opportunity"], name="unique_saved_opportunity")]

    def __str__(self):
        return f"{self.user} saved {self.opportunity}"
