from django.contrib import admin

from .models import ModelRun


@admin.register(ModelRun)
class ModelRunAdmin(admin.ModelAdmin):
    list_display = ["algorithm", "feature_version", "status", "executed_by", "created_at"]
    list_filter = ["algorithm", "status"]
    readonly_fields = ["parameters", "metrics", "feature_summary"]
