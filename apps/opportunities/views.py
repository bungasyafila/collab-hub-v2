from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.text import slugify

from apps.interactions.models import SavedOpportunity
from apps.notifications.models import Notification
from apps.recommendations.models import RecommendationEvent
from apps.skills.models import Skill
from data_science.recommendation import opportunity_match
from .forms import ApplicationForm, OpportunityForm
from .models import Opportunity, OpportunityApplication


OPPORTUNITY_CATEGORY_FILTERS = [
    ("competition", "Kompetisi"),
    ("scholarship", "Beasiswa"),
    ("funding", "Hibah & Pendanaan"),
    ("research_program", "Program Penelitian"),
    ("conference_publication", "Konferensi & Publikasi"),
    ("development_program", "Magang & Program Pengembangan"),
]
OPPORTUNITY_CATEGORY_VALUES = {
    "competition": [Opportunity.Category.COMPETITION],
    "scholarship": [Opportunity.Category.SCHOLARSHIP],
    "funding": [Opportunity.Category.FUNDING],
    "research_program": [Opportunity.Category.RESEARCH_PROGRAM, Opportunity.Category.RESEARCH],
    "conference_publication": [Opportunity.Category.CONFERENCE],
    "development_program": [Opportunity.Category.DEVELOPMENT, Opportunity.Category.INTERNSHIP, Opportunity.Category.EXCHANGE, Opportunity.Category.OTHER],
}


def opportunity_list(request):
    opportunities = Opportunity.objects.filter(status=Opportunity.Status.OPEN, deadline__gte=timezone.localdate()).select_related("owner").prefetch_related("skills")
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    skill_id = request.GET.get("skill", "")
    if query:
        opportunities = opportunities.filter(Q(title__icontains=query) | Q(organization__icontains=query) | Q(summary__icontains=query) | Q(description__icontains=query))
    if category in OPPORTUNITY_CATEGORY_VALUES:
        opportunities = opportunities.filter(category__in=OPPORTUNITY_CATEGORY_VALUES[category])
    else:
        category = ""
    if skill_id.isdigit():
        opportunities = opportunities.filter(skills__id=int(skill_id))
    page = Paginator(opportunities.distinct(), 12).get_page(request.GET.get("page"))
    if request.user.is_authenticated:
        for opportunity in page.object_list:
            opportunity.matching = opportunity_match(request.user, opportunity)
            opportunity.match_score_pct = opportunity.matching["score_pct"]
    saved_ids = set()
    if request.user.is_authenticated:
        saved_ids = set(SavedOpportunity.objects.filter(user=request.user, opportunity__in=page.object_list).values_list("opportunity_id", flat=True))
    return render(request, "opportunities/list.html", {"page": page, "query": query, "category": category, "skill_id": skill_id, "categories": OPPORTUNITY_CATEGORY_FILTERS, "skills": Skill.objects.order_by("name"), "saved_ids": saved_ids})


def opportunity_detail(request, slug):
    opportunity = get_object_or_404(Opportunity.objects.select_related("owner").prefetch_related("skills"), slug=slug)
    if opportunity.status == Opportunity.Status.ARCHIVED and request.user != opportunity.owner and not request.user.is_superuser:
        return HttpResponseForbidden("Peluang ini sudah diarsipkan.")
    saved = request.user.is_authenticated and SavedOpportunity.objects.filter(user=request.user, opportunity=opportunity).exists()
    event_id = request.GET.get("event")
    if event_id and request.user.is_authenticated:
        RecommendationEvent.objects.filter(pk=event_id, user=request.user, target_kind=RecommendationEvent.TargetKind.OPPORTUNITY, target_id=opportunity.pk, outcome=RecommendationEvent.Outcome.DISPLAYED).update(outcome=RecommendationEvent.Outcome.CLICKED, interacted_at=timezone.now())
    application = OpportunityApplication.objects.filter(applicant=request.user, opportunity=opportunity).first() if request.user.is_authenticated else None
    form = ApplicationForm(request.POST or None)
    if request.method == "POST":
        if not request.user.is_authenticated:
            return redirect("login")
        action = request.POST.get("action")
        if action == "save":
            SavedOpportunity.objects.get_or_create(user=request.user, opportunity=opportunity)
            if event_id:
                RecommendationEvent.objects.filter(pk=event_id, user=request.user, target_id=opportunity.pk).update(outcome=RecommendationEvent.Outcome.SAVED, interacted_at=timezone.now())
            messages.success(request, "Peluang disimpan.")
            return redirect("opportunity-detail", slug=slug)
        if action == "unsave":
            SavedOpportunity.objects.filter(user=request.user, opportunity=opportunity).delete()
            messages.success(request, "Peluang dihapus dari daftar tersimpan.")
            return redirect("opportunity-detail", slug=slug)
        if action == "apply" and form.is_valid() and opportunity.status == Opportunity.Status.OPEN and opportunity.deadline >= timezone.localdate():
            if opportunity.owner_id == request.user.id:
                form.add_error(None, "Kamu tidak dapat melamar peluang yang kamu buat.")
            elif application and application.status != OpportunityApplication.Status.WITHDRAWN:
                form.add_error(None, "Kamu sudah memiliki lamaran untuk peluang ini.")
            else:
                OpportunityApplication.objects.update_or_create(opportunity=opportunity, applicant=request.user, defaults={"message": form.cleaned_data["message"], "status": OpportunityApplication.Status.PENDING})
                if event_id:
                    RecommendationEvent.objects.filter(pk=event_id, user=request.user, target_id=opportunity.pk).update(outcome=RecommendationEvent.Outcome.APPLIED, interacted_at=timezone.now())
                if opportunity.owner_id:
                    Notification.objects.create(recipient=opportunity.owner, actor=request.user, kind=Notification.Kind.APPLICATION, message=f"Lamaran baru untuk {opportunity.title}.", url=f"/opportunities/{opportunity.slug}/applications/")
                messages.success(request, "Lamaran berhasil dikirim.")
                return redirect("my-applications")
    return render(request, "opportunities/detail.html", {"opportunity": opportunity, "saved": saved, "application": application, "form": form, "event_id": event_id})


@login_required
def opportunity_create(request):
    form = OpportunityForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        opportunity = form.save(commit=False)
        opportunity.owner = request.user
        base_slug = slugify(opportunity.title)[:180] or "opportunity"
        slug, suffix = base_slug, 2
        while Opportunity.objects.filter(slug=slug).exists():
            slug, suffix = f"{base_slug[:190]}-{suffix}", suffix + 1
        opportunity.slug = slug
        opportunity.full_clean()
        opportunity.save()
        form.sync_skills(opportunity)
        messages.success(request, "Peluang berhasil dipublikasikan.")
        return redirect("opportunity-detail", slug=opportunity.slug)
    return render(request, "opportunities/form.html", {"form": form, "heading": "Publikasikan peluang"})


@login_required
def opportunity_edit(request, slug):
    opportunity = get_object_or_404(Opportunity, slug=slug)
    if opportunity.owner_id != request.user.id and not request.user.is_superuser:
        return HttpResponseForbidden("Hanya pemilik peluang yang dapat mengubahnya.")
    form = OpportunityForm(request.POST or None, instance=opportunity)
    if request.method == "POST" and form.is_valid():
        opportunity = form.save(commit=False)
        opportunity.full_clean()
        opportunity.save()
        form.sync_skills(opportunity)
        messages.success(request, "Peluang diperbarui.")
        return redirect("opportunity-detail", slug=slug)
    return render(request, "opportunities/form.html", {"form": form, "heading": "Edit peluang"})


@login_required
def opportunity_delete(request, slug):
    opportunity = get_object_or_404(Opportunity, slug=slug)
    if opportunity.owner_id != request.user.id and not request.user.is_superuser:
        return HttpResponseForbidden("Hanya pemilik peluang yang dapat menghapusnya.")
    if request.method == "POST":
        opportunity.delete()
        messages.success(request, "Peluang dihapus.")
        return redirect("opportunity-list")
    return render(request, "opportunities/confirm_delete.html", {"opportunity": opportunity})


@login_required
def saved_list(request):
    saved = SavedOpportunity.objects.filter(user=request.user).select_related("opportunity")
    return render(request, "opportunities/saved.html", {"saved": saved})


@login_required
def my_applications(request):
    applications = OpportunityApplication.objects.filter(applicant=request.user).select_related("opportunity")
    return render(request, "opportunities/applications.html", {"applications": applications})


@login_required
def manage_applications(request, slug):
    opportunity = get_object_or_404(Opportunity, slug=slug)
    if opportunity.owner_id != request.user.id and not request.user.is_superuser:
        return HttpResponseForbidden("Hanya pemilik peluang yang dapat mengelola lamaran.")
    applications = opportunity.applications.select_related("applicant").order_by("-created_at")
    if request.method == "POST":
        application = get_object_or_404(OpportunityApplication, pk=request.POST.get("application_id"), opportunity=opportunity)
        status = request.POST.get("status")
        if status not in {OpportunityApplication.Status.ACCEPTED, OpportunityApplication.Status.REJECTED}:
            return HttpResponseForbidden("Status lamaran tidak valid.")
        application.status = status
        application.save(update_fields=["status", "updated_at"])
        Notification.objects.create(recipient=application.applicant, actor=request.user, kind=Notification.Kind.APPLICATION_UPDATED, message=f"Lamaranmu untuk {opportunity.title} diperbarui menjadi {application.get_status_display().lower()}.", url=f"/opportunities/applications/")
        messages.success(request, "Status lamaran diperbarui.")
        return redirect("manage-applications", slug=slug)
    return render(request, "opportunities/manage_applications.html", {"opportunity": opportunity, "applications": applications})


@login_required
def withdraw_application(request, application_id):
    application = get_object_or_404(OpportunityApplication, pk=application_id, applicant=request.user)
    if request.method == "POST" and application.status == OpportunityApplication.Status.PENDING:
        application.status = OpportunityApplication.Status.WITHDRAWN
        application.save(update_fields=["status", "updated_at"])
        messages.success(request, "Lamaran dibatalkan.")
    return redirect("my-applications")
