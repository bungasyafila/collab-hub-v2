import json
from collections import Counter
from datetime import date

import pandas as pd
import plotly.graph_objects as go
from django.db.models import Count
from django.utils import timezone

from apps.accounts.models import User
from apps.community.models import Comment, Post
from apps.messaging.models import Message
from apps.opportunities.models import Opportunity, OpportunityApplication
from apps.profiles.models import Profile
from apps.projects.models import Project
from apps.recommendations.models import RecommendationEvent
from apps.skills.models import UserSkill
from data_science.evaluation import recommendation_evaluation
from data_science.skill_gap import skill_gap_summary, skill_supply_demand
from .models import ModelRun

COLORS = {"cobalt": "#0759DC", "sky": "#5598F5", "mist": "#C5CCD5", "charcoal": "#30343A"}


def _style(figure, title, height=330):
    figure.update_layout(title=title, height=height, template="plotly_white", font={"family": "Inter, system-ui, sans-serif", "color": COLORS["charcoal"]}, margin={"l": 24, "r": 18, "t": 60, "b": 35}, legend={"orientation": "h", "y": -0.22}, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    return json.loads(figure.to_json())


def _read_date(value, field, errors):
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        errors.append(f"Tanggal {field} harus memakai format YYYY-MM-DD.")
        return None


def build_analytics_dashboard(start_value="", end_value=""):
    errors = []
    start = _read_date(start_value, "mulai", errors)
    end = _read_date(end_value, "akhir", errors)
    if start and end and start > end:
        errors.append("Tanggal mulai harus sebelum tanggal akhir.")
        start = end = None

    users = User.objects.count()
    students = User.objects.filter(role=User.Role.STUDENT).count()
    lecturers = User.objects.filter(role=User.Role.LECTURER).count()
    active_opportunities = Opportunity.objects.filter(status=Opportunity.Status.OPEN, deadline__gte=timezone.localdate()).count()
    active_projects = Project.objects.filter(status=Project.Status.ACTIVE).count()
    projects = Project.objects.count()
    applications = OpportunityApplication.objects.count()
    posts_count = Post.objects.count()
    comments = Comment.objects.count()
    messages_count = Message.objects.count()

    gaps = skill_gap_summary()
    gap_rows = gaps["rows"] if gaps["available"] else []
    skill_chart = None
    if gap_rows:
        chart_frame = skill_supply_demand().sort_values("demand", ascending=False).head(12).sort_values("demand", ascending=True)
        figure = go.Figure()
        figure.add_bar(x=chart_frame["supply"], y=chart_frame["skill"], orientation="h", name="Skill tersedia", marker_color=COLORS["sky"], hovertemplate="%{y}<br>Profil: %{x}<extra></extra>")
        figure.add_bar(x=chart_frame["demand"], y=chart_frame["skill"], orientation="h", name="Kebutuhan aktif", marker_color=COLORS["cobalt"], hovertemplate="%{y}<br>Kebutuhan: %{x}<extra></extra>")
        figure.update_layout(barmode="group", xaxis_title="Jumlah profil/persyaratan", yaxis_title="")
        skill_chart = _style(figure, "Pasokan dan kebutuhan skill")

    category_rows = list(Opportunity.objects.values("category").annotate(total=Count("id")).order_by("-total", "category"))
    category_chart = None
    if category_rows:
        labels = [Opportunity.Category(row["category"]).label for row in category_rows]
        figure = go.Figure(go.Pie(labels=labels, values=[row["total"] for row in category_rows], hole=0.62, marker={"colors": [COLORS["cobalt"], COLORS["sky"], "#8CB6F4", "#D9E7FB", "#B5BBC3", "#F0D8A8"]}, hovertemplate="%{label}<br>%{value} peluang<extra></extra>"))
        category_chart = _style(figure, "Peluang menurut kategori", 310)

    activity_frames = []
    for label, model in [("Posting", Post), ("Lamaran", OpportunityApplication), ("Proyek", Project), ("Pesan", Message)]:
        queryset = model.objects.all()
        if start:
            queryset = queryset.filter(created_at__date__gte=start)
        if end:
            queryset = queryset.filter(created_at__date__lte=end)
        values = list(queryset.values_list("created_at", flat=True))
        activity_frames.extend({"month": pd.Timestamp(value).to_period("M").strftime("%Y-%m"), "activity": label} for value in values)
    activity_chart = None
    if activity_frames:
        timeline = pd.DataFrame(activity_frames).groupby(["month", "activity"]).size().rename("events").reset_index()
        figure = go.Figure()
        palette = {"Posting": COLORS["cobalt"], "Lamaran": COLORS["sky"], "Proyek": COLORS["mist"], "Pesan": "#85B59B"}
        for label in ["Posting", "Lamaran", "Proyek", "Pesan"]:
            series_df = timeline[timeline["activity"] == label]
            if not series_df.empty:
                figure.add_scatter(x=series_df["month"], y=series_df["events"], mode="lines+markers", name=label, line={"color": palette[label]}, hovertemplate="%{x}<br>%{y} aktivitas<extra></extra>")
        figure.update_layout(xaxis_title="Bulan", yaxis_title="Aktivitas")
        activity_chart = _style(figure, "Aktivitas aplikasi berdasarkan bulan")

    evaluation = recommendation_evaluation()
    outcome_totals = dict(RecommendationEvent.objects.values_list("outcome").annotate(total=Count("id")))
    outcomes = [{"label": label, "total": outcome_totals.get(value, 0)} for value, label in RecommendationEvent.Outcome.choices]
    latest_model = ModelRun.objects.filter(algorithm="KMeans student skill segments").first()
    summary_cards = [
        {"label": "Total pengguna", "value": users}, {"label": "Mahasiswa", "value": students},
        {"label": "Dosen", "value": lecturers}, {"label": "Peluang aktif", "value": active_opportunities},
        {"label": "Proyek aktif", "value": active_projects}, {"label": "Lamaran", "value": applications},
    ]
    return {
        "summary": {"users": users, "students": students, "lecturers": lecturers, "active_opportunities": active_opportunities, "active_projects": active_projects, "projects": projects, "applications": applications, "posts": posts_count, "comments": comments, "messages": messages_count},
        "summary_cards": summary_cards,
        "skill_gaps": gaps, "skill_chart": skill_chart, "category_chart": category_chart, "activity_chart": activity_chart,
        "evaluation": evaluation, "recommendation_outcomes": outcomes, "latest_model": latest_model,
        "start": start.isoformat() if start else start_value, "end": end.isoformat() if end else end_value,
        "errors": errors, "contains_demo_data": User.objects.filter(is_demo=True).exists(),
    }


def chart_skill_proficiency():
    rows = list(UserSkill.objects.values("proficiency").annotate(total=Count("id")).order_by("proficiency"))
    if not rows:
        return None
    labels = dict(UserSkill.Proficiency.choices)
    figure = go.Figure(go.Bar(x=[labels.get(row["proficiency"], row["proficiency"]) for row in rows], y=[row["total"] for row in rows], marker_color=COLORS["sky"], hovertemplate="%{x}<br>%{y} profil skill<extra></extra>"))
    return _style(figure, "Tingkat kemahiran yang tercatat", 300)


def chart_user_interests():
    counter = Counter()
    for value in Profile.objects.values_list("interests", flat=True):
        counter.update({part.strip().casefold().capitalize() for part in (value or "").split(",") if part.strip()})
    if not counter:
        return None
    top = counter.most_common(10)
    figure = go.Figure(go.Bar(
        x=[count for _, count in reversed(top)],
        y=[name for name, _ in reversed(top)],
        orientation="h",
        marker_color=COLORS["sky"],
        hovertemplate="%{y}<br>%{x} profil<extra></extra>",
    ))
    figure.update_layout(xaxis_title="Jumlah profil", yaxis_title="")
    return _style(figure, "Minat yang tercatat pada profil")


def chart_cluster_scatter(model_run):
    points = (model_run.metrics or {}).get("scatter_points", []) if model_run else []
    if not points:
        return None
    palette = [COLORS["cobalt"], "#147B6C", "#7955B2", "#D39A35", "#D26672", COLORS["sky"]]
    figure = go.Figure()
    cluster_ids = sorted({point["cluster"] for point in points})
    for index, cluster_id in enumerate(cluster_ids):
        members = [point for point in points if point["cluster"] == cluster_id]
        figure.add_scatter(
            x=[point["x"] for point in members], y=[point["y"] for point in members],
            mode="markers", name=f"Cluster {cluster_id + 1}",
            marker={"size": 10, "color": palette[index % len(palette)], "opacity": 0.82},
            hovertemplate="Cluster %{text}<extra></extra>", text=[cluster_id + 1] * len(members),
        )
    figure.update_layout(xaxis_title="Komponen utama 1", yaxis_title="Komponen utama 2")
    return _style(figure, "Peta 2D profil hasil PCA", 370)
