from django.db.models import Count
from django.shortcuts import render
from django.utils import timezone

from apps.accounts.models import User
from apps.opportunities.models import Opportunity
from apps.projects.models import Project
from apps.recommendations.models import RecommendationEvent
from data_science.recommendation import collaborator_recommendations, opportunity_recommendations, project_recommendations
from data_science.skill_gap import trending_project_skills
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
    personalized_projects = []
    personalized_opportunities = []
    personalized_people = []
    trending_skills = trending_project_skills()
    if request.user.is_authenticated:
        recommendation_preview = list(RecommendationEvent.objects.filter(user=request.user, target_kind=RecommendationEvent.TargetKind.OPPORTUNITY).order_by("-created_at")[:3])
        personalized_projects = project_recommendations(request.user, limit=4)["items"]
        personalized_opportunities = opportunity_recommendations(request.user, limit=4)["items"]
        personalized_people = collaborator_recommendations(request.user, limit=3)["items"]
    context = {"stats": stats, "opportunities": opportunities, "recent_projects": recent_projects, "recommendation_preview": recommendation_preview, "personalized_projects": personalized_projects, "personalized_opportunities": personalized_opportunities, "personalized_people": personalized_people, "trending_skills": trending_skills, "contains_demo_data": User.objects.filter(is_demo=True).exists()}
    if request.user.is_superuser:
        context.update(build_admin_overview())
    return render(request, "core/home.html", context)
