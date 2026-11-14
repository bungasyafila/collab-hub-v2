from django.urls import path

from . import views

urlpatterns = [
    path("", views.feed, name="community-feed"),
    path("create/", views.post_create, name="post-create"),
    path("<int:post_id>/", views.post_detail, name="post-detail"),
    path("<int:post_id>/edit/", views.post_edit, name="post-edit"),
    path("<int:post_id>/delete/", views.post_delete, name="post-delete"),
    path("<int:post_id>/comment/", views.comment_create, name="comment-create"),
    path("<int:post_id>/react/", views.react, name="post-react"),
]
