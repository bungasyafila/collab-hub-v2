from django.contrib import admin

from .models import CollaborationRequest, Project, ProjectMember, ProjectSkillRequirement, Task


class ProjectSkillInline(admin.TabularInline):
    model = ProjectSkillRequirement
    extra = 0


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ["title", "owner", "status", "visibility", "deadline"]
    list_filter = ["status", "visibility"]
    search_fields = ["title", "owner__username", "description"]
    inlines = [ProjectSkillInline]


admin.site.register([ProjectMember, CollaborationRequest, Task])
