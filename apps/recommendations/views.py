from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from collections import Counter

from django.utils import timezone

from data_science.recommendation import collaborator_recommendations, opportunity_recommendations
from apps.projects.models import Project
from apps.skills.models import UserSkill, Skill
from .models import RecommendationEvent, RecommendationFeedback


@login_required
def recommendations(request):
    opportunity_result = opportunity_recommendations(request.user)
    people_result = collaborator_recommendations(request.user)
    events = []
    if opportunity_result["available"]:
        for item in opportunity_result["items"]:
            event = RecommendationEvent.objects.create(user=request.user, target_kind=RecommendationEvent.TargetKind.OPPORTUNITY, target_id=item["opportunity"].pk, target_label=item["opportunity"].title, target_url=f"/opportunities/{item['opportunity'].slug}/", rank=item["rank"], score=item["score"], reasons=item["reasons"])
            item["event_id"] = event.pk
            item["detail_url"] = f"/opportunities/{item['opportunity'].slug}/?event={event.pk}"
            events.append(event)
    if people_result["available"]:
        for item in people_result["items"]:
            RecommendationEvent.objects.create(user=request.user, target_kind=RecommendationEvent.TargetKind.PERSON, target_id=item["user"].pk, target_label=item["user"].get_full_name() or item["user"].username, target_url=f"/profile/{item['user'].pk}/", rank=item["rank"], score=item["score"], reasons=item["reasons"])
    current_skills = list(UserSkill.objects.filter(user=request.user).select_related("skill").order_by("skill__name"))
    skill_match_items = []
    missing_counts = Counter()
    if opportunity_result["available"]:
        for item in opportunity_result["items"]:
            required_names = sorted(set(item["matched_skills"] + item["missing_skills"]))
            skill_match_items.append({**item, "required_skills": required_names, "skill_match_pct": int(round(item["skill_match"] * 100))})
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
        "current_skills": current_skills,
        "skill_match_items": skill_match_items,
        "skill_gap_rows": skill_gap_rows,
        "team_projects": team_projects,
    })
