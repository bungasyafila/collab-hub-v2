from django.urls import path

from . import views

urlpatterns = [
    path("", views.opportunity_list, name="opportunity-list"),
    path("saved/", views.saved_list, name="saved-opportunities"),
    path("applications/", views.my_applications, name="my-applications"),
    path("applications/<int:application_id>/withdraw/", views.withdraw_application, name="application-withdraw"),
    path("create/", views.opportunity_create, name="opportunity-create"),
    path("<slug:slug>/applications/", views.manage_applications, name="manage-applications"),
    path("<slug:slug>/", views.opportunity_detail, name="opportunity-detail"),
    path("<slug:slug>/edit/", views.opportunity_edit, name="opportunity-edit"),
    path("<slug:slug>/delete/", views.opportunity_delete, name="opportunity-delete"),
]
