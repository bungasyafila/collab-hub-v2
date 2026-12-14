from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.models import User
from apps.skills.models import Skill, UserSkill
from data_science.recommendation import person_match
from .forms import ProfileForm
from .models import Profile
from .models import PortfolioItem, Achievement
from .forms import ProfileForm
from django import forms
from django.core.paginator import Paginator
from django.db.models import Q


@login_required
def my_profile(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    return render(request, "profiles/detail.html", {"profile": profile, "skills": UserSkill.objects.filter(user=request.user).select_related("skill")})


def public_profile(request, user_id):
    user = get_object_or_404(User.objects.select_related("profile"), pk=user_id)
    profile = user.profile
    if profile.visibility == Profile.Visibility.PRIVATE and request.user != user:
        return render(request, "profiles/private.html", status=403)
    if profile.visibility == Profile.Visibility.MEMBERS and not request.user.is_authenticated:
        return redirect("login")
    return render(request, "profiles/detail.html", {"profile": profile, "skills": UserSkill.objects.filter(user=user).select_related("skill"), "is_own_profile": request.user == user})


def people_search(request):
    users = User.objects.select_related("profile").prefetch_related("user_skills__skill", "portfolio_items").filter(profile__visibility=Profile.Visibility.PUBLIC)
    if request.user.is_authenticated:
        users = User.objects.select_related("profile").prefetch_related("user_skills__skill", "portfolio_items").filter(Q(profile__visibility__in=[Profile.Visibility.PUBLIC, Profile.Visibility.MEMBERS]) | Q(pk=request.user.pk))
    query = request.GET.get("q", "").strip()
    role = request.GET.get("role", "")
    skill_id = request.GET.get("skill", "")
    if query:
        users = users.filter(Q(username__icontains=query) | Q(first_name__icontains=query) | Q(last_name__icontains=query) | Q(institution__icontains=query) | Q(field_of_study__icontains=query) | Q(profile__bio__icontains=query) | Q(user_skills__skill__name__icontains=query))
    if role in User.Role.values:
        users = users.filter(role=role)
    if skill_id.isdigit():
        users = users.filter(user_skills__skill_id=int(skill_id))
    page = Paginator(users.distinct().order_by("first_name", "last_name", "username"), 18).get_page(request.GET.get("page"))
    if request.user.is_authenticated:
        for person in page.object_list:
            person.matching = person_match(request.user, person)
            person.match_score_pct = person.matching["score_pct"]
    return render(request, "profiles/people.html", {"page": page, "query": query, "role": role, "skill_id": skill_id, "roles": User.Role.choices, "skills": Skill.objects.order_by("name")})


@login_required
def edit_profile(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    form = ProfileForm(request.POST or None, request.FILES or None, instance=profile, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profil berhasil diperbarui.")
        return redirect("profile")
    return render(request, "profiles/edit.html", {"form": form})


class PortfolioItemForm(forms.ModelForm):
    class Meta:
        model = PortfolioItem
        fields = ["title", "description", "role", "url", "start_date", "end_date"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3}), "start_date": forms.DateInput(attrs={"type": "date"}), "end_date": forms.DateInput(attrs={"type": "date"})}


class AchievementForm(forms.ModelForm):
    class Meta:
        model = Achievement
        fields = ["title", "issuer", "awarded_on", "proof_url"]
        widgets = {"awarded_on": forms.DateInput(attrs={"type": "date"})}


@login_required
def portfolio_add(request):
    form = PortfolioItemForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        item.user = request.user
        item.save()
        messages.success(request, "Item portofolio ditambahkan.")
        return redirect("profile")
    return render(request, "profiles/item_form.html", {"form": form, "heading": "Tambah portofolio"})


@login_required
def portfolio_delete(request, item_id):
    item = get_object_or_404(PortfolioItem, pk=item_id, user=request.user)
    if request.method == "POST":
        item.delete()
        messages.success(request, "Item portofolio dihapus.")
    return redirect("profile")


@login_required
def portfolio_edit(request, item_id):
    item = get_object_or_404(PortfolioItem, pk=item_id, user=request.user)
    form = PortfolioItemForm(request.POST or None, instance=item)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Item portofolio diperbarui.")
        return redirect("profile")
    return render(request, "profiles/item_form.html", {"form": form, "heading": "Edit portofolio"})


@login_required
def achievement_add(request):
    form = AchievementForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        achievement = form.save(commit=False)
        achievement.user = request.user
        achievement.save()
        messages.success(request, "Pencapaian ditambahkan.")
        return redirect("profile")
    return render(request, "profiles/item_form.html", {"form": form, "heading": "Tambah pencapaian"})
