from django.contrib import admin

from .models import Comment, Post, Reaction


class CommentInline(admin.TabularInline):
    model = Comment
    extra = 0
    readonly_fields = ["author", "content", "created_at"]


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ["author", "post_type", "created_at"]
    list_filter = ["post_type", "created_at"]
    search_fields = ["author__username", "content"]
    inlines = [CommentInline]


admin.site.register([Comment, Reaction])
