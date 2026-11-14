from django.contrib import admin
from django.urls import include, path
from apps.core.views import home

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("profile/", include("apps.profiles.urls")),
    path("opportunities/", include("apps.opportunities.urls")),
    path("people/", include("apps.profiles.people_urls")),
    path("projects/", include("apps.projects.urls")),
    path("community/", include("apps.community.urls")),
    path("messages/", include("apps.messaging.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("data-engineering/", include("apps.data_engineering.urls")),
    path("recommendations/", include("apps.recommendations.urls")),
    path("analytics/", include("apps.analytics.urls")),
    path("", home, name="home"),
]
