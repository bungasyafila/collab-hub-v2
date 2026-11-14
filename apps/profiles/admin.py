from django.contrib import admin

from .models import Achievement, PortfolioItem, Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "visibility", "updated_at"]
    list_filter = ["visibility"]
    search_fields = ["user__username", "user__email", "bio"]


admin.site.register(PortfolioItem)
admin.site.register(Achievement)
