from django.urls import path

from .views import people_search

urlpatterns = [path("", people_search, name="people-search")]
