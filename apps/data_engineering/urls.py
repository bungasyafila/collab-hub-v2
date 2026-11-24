from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="data-engineering-dashboard"),
    path("imports/", views.imports, name="data-imports"),
    path("imports/<int:batch_id>/confirm/", views.confirm_import, name="data-import-confirm"),
    path("pipeline/run/", views.run_pipeline, name="data-pipeline-run"),
    path("export/skills.csv", views.export_skills, name="data-export-skills"),
    path("export/quality.xlsx", views.export_quality_excel, name="data-export-quality-excel"),
    path("export/users.xlsx", views.export_user_data_excel, name="data-export-users-excel"),
]
