from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from datetime import date
from django.shortcuts import redirect, render
from collections import Counter

from django.utils import timezone

from data_science.recommendation import collaborator_recommendations, opportunity_recommendations, project_recommendations
from apps.projects.models import Project
from apps.opportunities.models import Opportunity
from apps.skills.models import UserSkill, Skill
from .models import RecommendationEvent, RecommendationFeedback


@login_required
def recommendations(request):
    opportunity_result = opportunity_recommendations(request.user, limit=100)
    people_result = collaborator_recommendations(request.user)
    project_result = project_recommendations(request.user, limit=100)
    if people_result["available"]:
        for item in people_result["items"]:
            RecommendationEvent.objects.create(user=request.user, target_kind=RecommendationEvent.TargetKind.PERSON, target_id=item["user"].pk, target_label=item["user"].get_full_name() or item["user"].username, target_url=f"/profile/{item['user'].pk}/", rank=item["rank"], score=item["score"], reasons=item["reasons"])
    category_groups = {
        Opportunity.Category.COMPETITION: ("competition", "Kompetisi"),
        Opportunity.Category.SCHOLARSHIP: ("scholarship", "Beasiswa"),
        Opportunity.Category.FUNDING: ("funding", "Hibah & Pendanaan"),
        Opportunity.Category.RESEARCH: ("research", "Program Penelitian"),
        Opportunity.Category.RESEARCH_PROGRAM: ("research", "Program Penelitian"),
        Opportunity.Category.CONFERENCE: ("conference", "Konferensi & Publikasi"),
        Opportunity.Category.INTERNSHIP: ("development", "Magang & Program Pengembangan"),
        Opportunity.Category.DEVELOPMENT: ("development", "Magang & Program Pengembangan"),
        Opportunity.Category.EXCHANGE: ("exchange", "Pertukaran"),
        Opportunity.Category.OTHER: ("other", "Peluang Lainnya"),
    }
    recommendation_items = []
    for item in project_result["items"] if project_result["available"] else []:
        project = item["project"]
        recommendation_items.append({
            "kind": "project", "category_key": "project", "category_label": "Proyek & Kolaborasi",
            "object": project, "score_pct": item["team_score_pct"], "sort_score": item["team_score"] or 0,
            "team_score_pct": item["team_score_pct"], "matched_skills": item["matched_skills"],
            "missing_skills": item["missing_skills"], "team_covered": item["team_covered"],
            "team_missing": item["team_missing"], "contributes": item["contributes"],
            "team_coverage_pct": item["team_coverage_pct"], "vacancies": item["vacancies"],
            "team_match_available": item["team_match_available"],
            "personalized": item["personalized"],
            "member_count": item["member_count"], "pending_count": item["pending_count"],
            "rank": item["rank"], "reasons": item["reasons"], "team_score": item["team_score"],
        })
    for item in opportunity_result["items"] if opportunity_result["available"] else []:
        opportunity = item["opportunity"]
        category_key, category_label = category_groups.get(opportunity.category, (opportunity.category, opportunity.get_category_display()))
        recommendation_items.append({
            "kind": "opportunity", "category_key": category_key, "category_label": category_label,
            "object": opportunity, "score_pct": item["score_pct"], "sort_score": item["score"] or 0,
            "match_available": item["match_available"], "personalized": item["personalized"],
            "matched_skills": item["matched_skills"], "missing_skills": item["missing_skills"],
            "rank": item["rank"], "reasons": item["reasons"],
        })

    categories_by_key = {}
    for item in recommendation_items:
        categories_by_key[item["category_key"]] = item["category_label"]
    category_order = ["project", "competition", "scholarship", "funding", "research", "conference", "development", "exchange", "other"]
    category_options = [{"key": key, "label": categories_by_key[key]} for key in category_order if key in categories_by_key]
    selected_category = request.GET.get("category", "all")
    if selected_category != "all" and selected_category in categories_by_key:
        recommendation_items = [item for item in recommendation_items if item["category_key"] == selected_category]
    else:
        selected_category = "all"

    selected_sort = request.GET.get("sort", "relevant")
    if selected_sort == "deadline":
        recommendation_items.sort(key=lambda item: (getattr(item["object"], "deadline", None) is None, getattr(item["object"], "deadline", None) or date.max, -item["sort_score"]))
    elif selected_sort == "newest":
        recommendation_items.sort(key=lambda item: item["object"].created_at, reverse=True)
    else:
        selected_sort = "relevant"
        recommendation_items.sort(key=lambda item: (-item["sort_score"], item["object"].title.casefold()))
    recommendation_page = Paginator(recommendation_items, 9).get_page(request.GET.get("page"))
    for item in recommendation_page.object_list:
        if item["kind"] == "project":
            project = item["object"]
            RecommendationEvent.objects.create(user=request.user, target_kind=RecommendationEvent.TargetKind.PROJECT, target_id=project.pk, target_label=project.title, target_url=f"/projects/{project.slug}/", rank=item["rank"], score=item["team_score"], reasons=item["reasons"], feature_version="team-skill-coverage-v2")
        else:
            opportunity = item["object"]
            event = RecommendationEvent.objects.create(user=request.user, target_kind=RecommendationEvent.TargetKind.OPPORTUNITY, target_id=opportunity.pk, target_label=opportunity.title, target_url=f"/opportunities/{opportunity.slug}/", rank=item["rank"], score=item["sort_score"], reasons=item["reasons"])
            item["event_id"] = event.pk
            item["detail_url"] = f"/opportunities/{opportunity.slug}/?event={event.pk}"
    current_skills = list(UserSkill.objects.filter(user=request.user).select_related("skill").order_by("skill__name"))
    skill_match_items = []
    missing_counts = Counter()
    if opportunity_result["available"]:
        for item in opportunity_result["items"]:
            required_names = sorted(set(item["matched_skills"] + item["missing_skills"]))
            skill_match_items.append({**item, "detail_url": f"/opportunities/{item['opportunity'].slug}/", "required_skills": required_names, "skill_match_pct": int(round(item["skill_match"] * 100))})
            missing_counts.update(item["missing_skills"])
    skill_gap_rows = []
    for skill_name, count in missing_counts.most_common(8):
        normalized = " ".join(skill_name.casefold().split())
        skill = Skill.objects.filter(normalized_name=normalized).first()
        skill_gap_rows.append({"name": skill_name, "opportunity_count": count, "skill_id": skill.pk if skill else None})
    team_projects = Project.objects.filter(
        visibility=Project.Visibility.PUBLIC,
        status__in=[Project.Status.PLANNING, Project.Status.ACTIVE],
        skills__isnull=False,
    ).distinct().order_by("deadline", "title")[:6]
    if request.method == "POST":
        event = RecommendationEvent.objects.filter(pk=request.POST.get("event_id"), user=request.user).first()
        if event:
            relevant = request.POST.get("relevant") == "yes"
            RecommendationFeedback.objects.create(user=request.user, target_kind=event.target_kind, target_id=event.target_id, is_relevant=relevant, comment=request.POST.get("comment", "")[:500])
            event.outcome = RecommendationEvent.Outcome.CLICKED if relevant else RecommendationEvent.Outcome.IGNORED
            event.interacted_at = timezone.now()
            event.save(update_fields=["outcome", "interacted_at"])
            messages.success(request, "Terima kasih, feedback rekomendasi tercatat.")
            return redirect("recommendations")
    return render(request, "recommendations/list.html", {
        "opportunity_result": opportunity_result,
        "people_result": people_result,
        "project_result": project_result,
        "recommendation_page": recommendation_page,
        "category_options": category_options,
        "selected_category": selected_category,
        "selected_sort": selected_sort,
        "current_skills": current_skills,
        "skill_match_items": skill_match_items,
        "skill_gap_rows": skill_gap_rows,
        "team_projects": team_projects,
    })
