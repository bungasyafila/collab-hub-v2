import csv

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from plotly.offline import get_plotlyjs

from apps.projects.models import Project, ProjectMember
from data_science.clustering import build_student_clusters
from data_science.skill_gap import skill_supply_demand
from data_science.team_matching import team_match
from .models import ModelRun
from .services import build_analytics_dashboard, chart_cluster_scatter, chart_skill_proficiency, chart_user_interests


def plotly_bundle(request):
    bundle = cache.get("collab-hub-plotly-js")
    if bundle is None:
        bundle = get_plotlyjs()
        cache.set("collab-hub-plotly-js", bundle, 86400)
    response = HttpResponse(bundle, content_type="application/javascript; charset=utf-8")
    response["Cache-Control"] = "public, max-age=86400"
    return response


@login_required
def dashboard(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Dashboard analitik hanya tersedia bagi administrator.")
    data = build_analytics_dashboard(request.GET.get("start", ""), request.GET.get("end", ""))
    data["proficiency_chart"] = chart_skill_proficiency()
    data["interest_chart"] = chart_user_interests()
    data["cluster_chart"] = chart_cluster_scatter(data["latest_model"])
    return render(request, "analytics/dashboard.html", data)


@login_required
def run_clustering(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Clustering hanya dapat dijalankan administrator.")
    if request.method == "POST":
        result = build_student_clusters(actor=request.user)
        if result["status"] == "succeeded":
            messages.success(request, f"Clustering selesai: {result['n_clusters']} cluster dari {result['users']} profil.")
        else:
            messages.warning(request, result["reason"])
    return redirect("analytics-dashboard")


@login_required
def team_matching(request, project_slug):
    project = get_object_or_404(Project.objects.select_related("owner").prefetch_related("skills"), slug=project_slug)
    is_member = ProjectMember.objects.filter(project=project, user=request.user).exists()
    public_project = project.visibility == Project.Visibility.PUBLIC and project.status in [Project.Status.PLANNING, Project.Status.ACTIVE]
    if project.owner_id != request.user.id and not is_member and not request.user.is_superuser and not public_project:
        return HttpResponseForbidden("Hanya pemilik dan anggota proyek yang dapat melihat kandidat tim.")
    result = team_match(project, actor=request.user)
    ModelRun.objects.create(
        algorithm="Greedy complementary team matching", feature_version="team-skill-coverage-v2",
        status=ModelRun.Status.SUCCEEDED if result["available"] else ModelRun.Status.INSUFFICIENT_DATA,
        parameters={"project_id": project.pk, "candidate_limit": 5},
        metrics={"coverage_pct": result.get("coverage_pct"), "initial_coverage_pct": result.get("initial_coverage_pct")},
        feature_summary={"required_skill_count": project.skills.count(), "recommended_candidates": len(result["candidates"]), "remaining_skill_count": len(result["missing"])},
        executed_by=request.user,
    )
    return render(request, "analytics/team_matching.html", {"project": project, "result": result})


@login_required
def export_skill_gap(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Ekspor analitik hanya tersedia bagi administrator.")
    frame = skill_supply_demand()
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="collabhub-skill-gap.csv"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(["skill", "profile_supply", "opportunity_demand", "project_demand", "total_demand", "gap", "gap_ratio"])
    for row in frame.to_dict(orient="records"):
        writer.writerow([row["skill"], row["supply"], row["opportunity_demand"], row["project_demand"], row["demand"], row["gap"], row["gap_ratio"]])
    return response
