"""Database-backed aggregate charts for the shared superuser home page."""
import json

import plotly.graph_objects as go
from django.db.models import Count
from django.db.models.functions import TruncMonth

from apps.accounts.models import User
from apps.community.models import Comment, Post, Reaction
from apps.opportunities.models import Opportunity
from apps.projects.models import Project
from apps.skills.models import Skill, UserSkill


COLORS = ["#075be5", "#5598f5", "#147b6c", "#7955b2", "#d39a35", "#d26672"]


def _figure_data(figure):
    figure.update_layout(
        template="plotly_white",
        font={"family": "Inter, system-ui, sans-serif", "color": "#30343b"},
        margin={"l": 24, "r": 18, "t": 55, "b": 38},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend={"orientation": "h", "y": -0.24},
    )
    return json.loads(figure.to_json())


def _monthly_counts(model, date_field="created_at"):
    return list(
        model.objects.annotate(month=TruncMonth(date_field))
        .values("month").annotate(total=Count("pk")).order_by("month")
    )


def build_admin_overview():
    role_counts = dict(User.objects.values_list("role").annotate(total=Count("pk")))
    role_labels = dict(User.Role.choices)
    role_rows = [(role_labels.get(role, role), total) for role, total in role_counts.items()]

    growth_rows = _monthly_counts(User, "date_joined")
    growth_chart = None
    if growth_rows:
        running_total = 0
        months, totals = [], []
        for row in growth_rows:
            running_total += row["total"]
            months.append(row["month"].strftime("%b %Y"))
            totals.append(running_total)
        figure = go.Figure(go.Scatter(
            x=months, y=totals, mode="lines+markers", fill="tozeroy",
            line={"color": COLORS[0], "width": 3}, fillcolor="rgba(7,91,229,0.10)",
            hovertemplate="%{x}<br>%{y} pengguna terdaftar<extra></extra>",
        ))
        figure.update_layout(title="Pertumbuhan pengguna", xaxis_title="Bulan", yaxis_title="Total kumulatif")
        growth_chart = _figure_data(figure)

    role_chart = None
    if role_rows:
        figure = go.Figure(go.Pie(
            labels=[row[0] for row in role_rows], values=[row[1] for row in role_rows],
            hole=0.6, marker={"colors": COLORS},
            hovertemplate="%{label}<br>%{value} akun<extra></extra>",
        ))
        figure.update_layout(title="Distribusi role pengguna")
        role_chart = _figure_data(figure)

    project_rows = list(Project.objects.values("status").annotate(total=Count("pk")).order_by("status"))
    project_chart = None
    if project_rows:
        project_labels = {value: label for value, label in Project.Status.choices}
        figure = go.Figure(go.Bar(
            x=[project_labels.get(row["status"], row["status"]) for row in project_rows],
            y=[row["total"] for row in project_rows], marker_color=COLORS[1],
            hovertemplate="%{x}<br>%{y} proyek<extra></extra>",
        ))
        figure.update_layout(title="Proyek menurut status", xaxis_title="Status", yaxis_title="Jumlah")
        project_chart = _figure_data(figure)

    category_rows = list(Opportunity.objects.values("category").annotate(total=Count("pk")).order_by("-total", "category"))
    opportunity_chart = None
    if category_rows:
        category_labels = {value: label for value, label in Opportunity.Category.choices}
        figure = go.Figure(go.Pie(
            labels=[category_labels.get(row["category"], row["category"]) for row in category_rows],
            values=[row["total"] for row in category_rows], hole=0.6,
            marker={"colors": COLORS}, hovertemplate="%{label}<br>%{value} peluang<extra></extra>",
        ))
        figure.update_layout(title="Peluang menurut kategori")
        opportunity_chart = _figure_data(figure)

    skill_rows = list(UserSkill.objects.values("skill__name").annotate(total=Count("user_id", distinct=True)).order_by("-total", "skill__name")[:10])
    skill_chart = None
    if skill_rows:
        sorted_rows = list(reversed(skill_rows))
        figure = go.Figure(go.Bar(
            x=[row["total"] for row in sorted_rows], y=[row["skill__name"] for row in sorted_rows],
            orientation="h", marker_color=COLORS[2],
            hovertemplate="%{y}<br>%{x} pengguna<extra></extra>",
        ))
        figure.update_layout(title="10 skill teratas", xaxis_title="Jumlah pengguna", yaxis_title="")
        skill_chart = _figure_data(figure)

    community_models = [("Posting", Post), ("Komentar", Comment), ("Reaksi", Reaction)]
    community_months = {}
    for label, model in community_models:
        for row in _monthly_counts(model):
            key = row["month"]
            community_months.setdefault(key, {})[label] = row["total"]
    community_chart = None
    if community_months:
        months = sorted(community_months)
        figure = go.Figure()
        for index, (label, _) in enumerate(community_models):
            figure.add_scatter(
                x=[month.strftime("%b %Y") for month in months],
                y=[community_months[month].get(label, 0) for month in months],
                mode="lines+markers", name=label, line={"color": COLORS[index]},
                hovertemplate="%{x}<br>%{y} aktivitas<extra></extra>",
            )
        figure.update_layout(title="Aktivitas komunitas", xaxis_title="Bulan", yaxis_title="Aktivitas")
        community_chart = _figure_data(figure)

    return {
        "admin_stats": {
            "users": User.objects.count(),
            "students": User.objects.filter(role=User.Role.STUDENT).count(),
            "lecturers": User.objects.filter(role=User.Role.LECTURER).count(),
            "projects": Project.objects.count(),
            "opportunities": Opportunity.objects.count(),
            "skills": Skill.objects.count(),
            "posts": Post.objects.count(),
        },
        "admin_charts": {
            "user_growth": growth_chart,
            "role_distribution": role_chart,
            "project_status": project_chart,
            "opportunity_categories": opportunity_chart,
            "top_skills": skill_chart,
            "community_activity": community_chart,
        },
        "admin_has_demo_data": User.objects.filter(is_demo=True).exists(),
    }
