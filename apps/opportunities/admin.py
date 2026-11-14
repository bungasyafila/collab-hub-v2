from django.contrib import admin

from .models import Opportunity, OpportunityApplication, OpportunitySkillRequirement


class OpportunitySkillInline(admin.TabularInline):
    model = OpportunitySkillRequirement
    extra = 0


@admin.register(Opportunity)
class OpportunityAdmin(admin.ModelAdmin):
    list_display = ["title", "category", "organization", "deadline", "status", "owner"]
    list_filter = ["category", "status"]
    search_fields = ["title", "organization", "summary"]
    prepopulated_fields = {"slug": ("title",)}
    inlines = [OpportunitySkillInline]


@admin.register(OpportunityApplication)
class OpportunityApplicationAdmin(admin.ModelAdmin):
    list_display = ["opportunity", "applicant", "status", "created_at"]
    list_filter = ["status"]
    search_fields = ["opportunity__title", "applicant__username"]
