from django.urls import path

from . import views

urlpatterns = [
    path("vendor/plotly.min.js", views.plotly_bundle, name="plotly-bundle"),
    path("", views.dashboard, name="analytics-dashboard"),
    path("clustering/run/", views.run_clustering, name="analytics-run-clustering"),
    path("team-matching/<slug:project_slug>/", views.team_matching, name="team-matching"),
    path("export/skills.csv", views.export_skill_gap, name="analytics-export-skills"),
]
