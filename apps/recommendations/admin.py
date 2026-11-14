from django.contrib import admin

from .models import RecommendationEvent, RecommendationFeedback


@admin.register(RecommendationEvent)
class RecommendationEventAdmin(admin.ModelAdmin):
    list_display = ["user", "target_kind", "target_label", "rank", "score", "outcome", "created_at"]
    list_filter = ["target_kind", "outcome"]
    search_fields = ["user__username", "target_label"]
    readonly_fields = ["reasons", "score"]


admin.site.register(RecommendationFeedback)
