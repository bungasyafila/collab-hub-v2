from django.db.models import Count
from django.shortcuts import render
from django.utils import timezone

from apps.accounts.models import User
from apps.opportunities.models import Opportunity
from apps.projects.models import Project
from apps.recommendations.models import RecommendationEvent
from .admin_dashboard import build_admin_overview


def home(request):
    today = timezone.localdate()
    opportunities = Opportunity.objects.filter(status=Opportunity.Status.OPEN, deadline__gte=today).order_by("deadline")[:4]
    stats = {
        "users": User.objects.count(),
        "opportunities": Opportunity.objects.filter(status=Opportunity.Status.OPEN, deadline__gte=today).count(),
        "projects": Project.objects.filter(status=Project.Status.ACTIVE).count(),
    }
    recent_projects = Project.objects.filter(visibility=Project.Visibility.PUBLIC, status__in=[Project.Status.PLANNING, Project.Status.ACTIVE]).annotate(member_count=Count("memberships", distinct=True)).select_related("owner")[:3]
    recommendation_preview = []
    if request.user.is_authenticated:
        recommendation_preview = list(RecommendationEvent.objects.filter(user=request.user, target_kind=RecommendationEvent.TargetKind.OPPORTUNITY).order_by("-created_at")[:3])
    context = {"stats": stats, "opportunities": opportunities, "recent_projects": recent_projects, "recommendation_preview": recommendation_preview, "contains_demo_data": User.objects.filter(is_demo=True).exists()}
    if request.user.is_superuser:
        context.update(build_admin_overview())
    return render(request, "core/home.html", context)
