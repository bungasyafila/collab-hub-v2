from django.urls import path

from . import views

urlpatterns = [
    path("", views.my_profile, name="profile"),
    path("edit/", views.edit_profile, name="profile-edit"),
    path("portfolio/add/", views.portfolio_add, name="portfolio-add"),
    path("portfolio/<int:item_id>/edit/", views.portfolio_edit, name="portfolio-edit"),
    path("portfolio/<int:item_id>/delete/", views.portfolio_delete, name="portfolio-delete"),
    path("achievements/add/", views.achievement_add, name="achievement-add"),
    path("<int:user_id>/", views.public_profile, name="public-profile"),
]
