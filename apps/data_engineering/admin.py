from django.contrib import admin

from .models import DataQualityResult, ImportBatch, PipelineRun


@admin.register(ImportBatch)
class ImportBatchAdmin(admin.ModelAdmin):
    list_display = ["source_filename", "target", "status", "owner", "input_rows", "created_at"]
    list_filter = ["target", "status"]
    search_fields = ["source_filename", "owner__username"]
    readonly_fields = ["preview", "staged_rows", "errors"]


class DataQualityInline(admin.TabularInline):
    model = DataQualityResult
    extra = 0
    readonly_fields = ["dataset", "record_count", "score", "metrics"]


@admin.register(PipelineRun)
class PipelineRunAdmin(admin.ModelAdmin):
    list_display = ["name", "status", "started_at", "ended_at", "input_rows", "output_rows"]
    list_filter = ["status"]
    inlines = [DataQualityInline]
