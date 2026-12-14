from django.urls import path

from . import views

urlpatterns = [
    path("", views.project_list, name="project-list"),
    path("my-teams/", views.my_teams, name="my-teams"),
    path("requests/", views.my_requests, name="project-requests"),
    path("create/", views.project_create, name="project-create"),
    path("<slug:slug>/", views.project_detail, name="project-detail"),
    path("<slug:slug>/edit/", views.project_edit, name="project-edit"),
    path("<slug:slug>/delete/", views.project_delete, name="project-delete"),
    path("<slug:slug>/tasks/add/", views.task_add, name="task-add"),
    path("<slug:slug>/tasks/<int:task_id>/status/", views.task_status, name="task-status"),
    path("<slug:slug>/members/<int:member_id>/remove/", views.member_remove, name="member-remove"),
]
