from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Prefetch
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render

from apps.notifications.models import Notification
from apps.accounts.models import User
from .forms import CommentForm, PostForm
from .models import Comment, Post, Reaction
from data_science.skill_gap import trending_project_skills


def _trending_context():
    trending = trending_project_skills()

    def chart_rows(rows, value_key):
        return [
            {"skill": row["skill"], "skill_id": int(row["skill_id"]), "value": int(row[value_key])}
            for row in rows
        ]

    chart_data = {
        "demanded": chart_rows(trending["demanded"], "project_demand"),
        "owned": chart_rows(trending["common"], "supply"),
        "gaps": [
            {
                "skill": row["skill"], "skill_id": int(row["skill_id"]),
                "demand": int(row["project_demand"]), "supply": int(row["supply"]),
                "gap": int(row["gap"]),
            }
            for row in trending["gaps"]
        ],
    }
    return {
        "trending_skills": trending,
        "trending_chart_data": chart_data,
        "contains_demo_data": User.objects.filter(is_demo=True).exists(),
    }


def feed(request):
    posts = Post.objects.select_related("author").annotate(reaction_count=Count("reactions", distinct=True), comment_count=Count("comments", distinct=True)).prefetch_related(Prefetch("comments", queryset=Comment.objects.filter(parent__isnull=True).select_related("author"))).order_by("-created_at", "-pk")
    page = Paginator(posts, 15).get_page(request.GET.get("page"))
    reacted_ids = set()
    if request.user.is_authenticated:
        reacted_ids = set(Reaction.objects.filter(user=request.user, post__in=page.object_list).values_list("post_id", flat=True))
    return render(request, "community/feed.html", {"page": page, "post_form": PostForm(), "comment_form": CommentForm(), "reacted_ids": reacted_ids, **_trending_context()})


@login_required
def post_create(request):
    form = PostForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        messages.success(request, "Postingan dibagikan ke komunitas.")
        return redirect("community-feed")
    posts = Paginator(Post.objects.select_related("author").annotate(reaction_count=Count("reactions"), comment_count=Count("comments")).prefetch_related("comments__author").order_by("-created_at", "-pk"), 15).get_page(1)
    return render(request, "community/feed.html", {"page": posts, "post_form": form, "comment_form": CommentForm(), "reacted_ids": set(), **_trending_context()})


def post_detail(request, post_id):
    post = get_object_or_404(Post.objects.select_related("author").annotate(reaction_count=Count("reactions"), comment_count=Count("comments")), pk=post_id)
    reacted = request.user.is_authenticated and post.reactions.filter(user=request.user).exists()
    comments = post.comments.filter(parent__isnull=True).select_related("author").prefetch_related("replies__author")
    return render(request, "community/detail.html", {"post": post, "comments": comments, "reacted": reacted, "comment_form": CommentForm()})


@login_required
def post_edit(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if post.author_id != request.user.id and not request.user.is_superuser:
        return HttpResponseForbidden("Kamu hanya dapat mengubah postingan milikmu.")
    form = PostForm(request.POST or None, request.FILES or None, instance=post)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Postingan diperbarui.")
        return redirect("community-feed")
    return render(request, "community/post_form.html", {"form": form, "heading": "Edit postingan"})


@login_required
def post_delete(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if post.author_id != request.user.id and not request.user.is_superuser:
        return HttpResponseForbidden("Kamu hanya dapat menghapus postingan milikmu.")
    if request.method == "POST":
        post.delete()
        messages.success(request, "Postingan dihapus.")
    return redirect("community-feed")


@login_required
def comment_create(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    form = CommentForm(request.POST)
    parent = None
    parent_id = request.POST.get("parent_id")
    if parent_id:
        parent = get_object_or_404(Comment, pk=parent_id, post=post)
    if request.method == "POST" and form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.author = request.user
        comment.parent = parent
        comment.save()
        if post.author_id != request.user.id:
            Notification.objects.create(recipient=post.author, actor=request.user, kind=Notification.Kind.POST_COMMENT, message=f"{request.user.get_full_name() or request.user.username} mengomentari postinganmu.", url=f"/community/{post.pk}/")
        messages.success(request, "Komentar ditambahkan.")
    return redirect("post-detail", post_id=post_id)


@login_required
def react(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if request.method == "POST":
        reaction, created = Reaction.objects.get_or_create(post=post, user=request.user, kind=Reaction.Kind.LIKE)
        if not created:
            reaction.delete()
        elif post.author_id != request.user.id:
            Notification.objects.create(recipient=post.author, actor=request.user, kind=Notification.Kind.POST_REACTION, message=f"{request.user.get_full_name() or request.user.username} menyukai postinganmu.", url=f"/community/{post.pk}/")
    return redirect(request.POST.get("next") or "community-feed")
