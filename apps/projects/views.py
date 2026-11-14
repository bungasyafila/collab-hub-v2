from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify

from apps.accounts.models import User
from apps.notifications.models import Notification
from .forms import JoinRequestForm, ProjectForm, TaskForm
from .models import CollaborationRequest, Project, ProjectMember, Task

User = get_user_model()


def project_list(request):
    projects = Project.objects.filter(visibility=Project.Visibility.PUBLIC)
    if request.user.is_authenticated:
        projects = (projects | Project.objects.filter(memberships__user=request.user)).distinct()
    projects = projects.annotate(member_count=Count("memberships", distinct=True)).select_related("owner").order_by("-updated_at", "title")
    query = request.GET.get("q", "").strip()
    if query:
        projects = projects.filter(Q(title__icontains=query) | Q(description__icontains=query) | Q(category__icontains=query))
    page = Paginator(projects, 12).get_page(request.GET.get("page"))
    member_ids = set()
    if request.user.is_authenticated:
        member_ids = set(ProjectMember.objects.filter(user=request.user, project__in=page.object_list).values_list("project_id", flat=True))
    return render(request, "projects/list.html", {"page": page, "query": query, "member_ids": member_ids})


def project_detail(request, slug):
    project = get_object_or_404(Project.objects.select_related("owner").prefetch_related("skills", "memberships__user", "tasks"), slug=slug)
    is_member = request.user.is_authenticated and ProjectMember.objects.filter(project=project, user=request.user).exists()
    if project.visibility == Project.Visibility.PRIVATE and not (is_member or request.user == project.owner or request.user.is_superuser):
        return HttpResponseForbidden("Proyek ini hanya dapat dilihat oleh anggota.")
    join_form = JoinRequestForm(request.POST or None)
    if request.method == "POST" and request.POST.get("action") == "join":
        if not request.user.is_authenticated:
            return redirect("login")
        if is_member or project.owner_id == request.user.id:
            join_form.add_error(None, "Kamu sudah menjadi anggota proyek ini.")
        elif project.status in (Project.Status.COMPLETED, Project.Status.ARCHIVED):
            join_form.add_error(None, "Proyek ini tidak menerima anggota baru.")
        elif join_form.is_valid():
            join_request, created = CollaborationRequest.objects.update_or_create(project=project, requester=request.user, defaults={"message": join_form.cleaned_data["message"], "status": CollaborationRequest.Status.PENDING})
            if created:
                Notification.objects.create(recipient=project.owner, actor=request.user, kind=Notification.Kind.PROJECT_REQUEST, message=f"{request.user.get_full_name() or request.user.username} meminta bergabung ke {project.title}.", url=f"/projects/{project.slug}/")
            messages.success(request, "Permintaan bergabung dikirim.")
            return redirect("project-detail", slug=slug)
    pending_request = CollaborationRequest.objects.filter(project=project, requester=request.user, status=CollaborationRequest.Status.PENDING).first() if request.user.is_authenticated else None
    incoming = CollaborationRequest.objects.filter(project=project, status=CollaborationRequest.Status.PENDING).select_related("requester") if request.user == project.owner else []
    return render(request, "projects/detail.html", {"project": project, "is_member": is_member, "join_form": join_form, "pending_request": pending_request, "incoming": incoming, "task_choices": Task.Status.choices, "can_team_match": is_member or project.owner_id == request.user.pk or request.user.is_superuser})


@login_required
def project_create(request):
    form = ProjectForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        project = form.save(commit=False)
        project.owner = request.user
        base = slugify(project.title)[:190] or "project"
        project.slug = base
        suffix = 2
        while Project.objects.filter(slug=project.slug).exists():
            project.slug = f"{base[:195]}-{suffix}"
            suffix += 1
        project.save()
        form.sync_skills(project)
        ProjectMember.objects.create(project=project, user=request.user, role=ProjectMember.Role.OWNER)
        messages.success(request, "Proyek dibuat.")
        return redirect("project-detail", slug=project.slug)
    return render(request, "projects/form.html", {"form": form, "heading": "Buat proyek"})


@login_required
def project_edit(request, slug):
    project = get_object_or_404(Project, slug=slug)
    if project.owner_id != request.user.id and not request.user.is_superuser:
        return HttpResponseForbidden("Hanya pemilik yang dapat mengubah proyek ini.")
    form = ProjectForm(request.POST or None, instance=project)
    if request.method == "POST" and form.is_valid():
        project = form.save(commit=False)
        project.save()
        form.sync_skills(project)
        messages.success(request, "Proyek diperbarui.")
        return redirect("project-detail", slug=slug)
    return render(request, "projects/form.html", {"form": form, "heading": "Edit proyek"})


@login_required
def project_delete(request, slug):
    project = get_object_or_404(Project, slug=slug)
    if project.owner_id != request.user.id and not request.user.is_superuser:
        return HttpResponseForbidden("Hanya pemilik yang dapat menghapus proyek ini.")
    if request.method == "POST":
        project.delete()
        messages.success(request, "Proyek dihapus.")
        return redirect("project-list")
    return render(request, "projects/confirm_delete.html", {"project": project})


@login_required
def task_add(request, slug):
    project = get_object_or_404(Project, slug=slug)
    is_member = ProjectMember.objects.filter(project=project, user=request.user).exists()
    if not is_member:
        return HttpResponseForbidden("Hanya anggota proyek yang dapat menambah tugas.")
    form = TaskForm(request.POST or None, project=project)
    if request.method == "POST" and form.is_valid():
        task = form.save(commit=False)
        task.project = project
        task.save()
        messages.success(request, "Tugas ditambahkan.")
        return redirect("project-detail", slug=slug)
    return render(request, "projects/form.html", {"form": form, "heading": f"Tambah tugas · {project.title}"})


@login_required
def task_status(request, slug, task_id):
    project = get_object_or_404(Project, slug=slug)
    task = get_object_or_404(Task, pk=task_id, project=project)
    is_member = ProjectMember.objects.filter(project=project, user=request.user).exists()
    if not is_member:
        return HttpResponseForbidden("Hanya anggota proyek yang dapat mengubah status tugas.")
    status = request.POST.get("status")
    if request.method == "POST" and status in Task.Status.values:
        if request.user == project.owner or task.assignee_id in (None, request.user.pk):
            task.status = status
            task.save(update_fields=["status", "updated_at"])
            messages.success(request, "Status tugas diperbarui.")
        else:
            return HttpResponseForbidden("Hanya penanggung jawab atau pemilik proyek yang dapat mengubah tugas ini.")
    return redirect("project-detail", slug=slug)


@login_required
def member_remove(request, slug, member_id):
    project = get_object_or_404(Project, slug=slug)
    if project.owner_id != request.user.id and not request.user.is_superuser:
        return HttpResponseForbidden("Hanya pemilik proyek yang dapat mengelola anggota.")
    membership = get_object_or_404(ProjectMember, pk=member_id, project=project)
    if request.method == "POST" and membership.role != ProjectMember.Role.OWNER:
        membership.delete()
        messages.success(request, "Anggota dikeluarkan dari proyek.")
    return redirect("project-detail", slug=slug)


@login_required
def my_requests(request):
    incoming = CollaborationRequest.objects.filter(project__owner=request.user, status=CollaborationRequest.Status.PENDING).select_related("project", "requester")
    sent = CollaborationRequest.objects.filter(requester=request.user).select_related("project")
    if request.method == "POST":
        request_id = request.POST.get("request_id")
        decision = request.POST.get("decision")
        join_request = get_object_or_404(CollaborationRequest.objects.select_related("project"), pk=request_id)
        if join_request.project.owner_id != request.user.id and not request.user.is_superuser:
            return HttpResponseForbidden("Kamu tidak dapat mengelola permintaan proyek ini.")
        if join_request.status != CollaborationRequest.Status.PENDING or decision not in {"accept", "reject"}:
            return HttpResponseForbidden("Permintaan ini tidak lagi menunggu keputusan.")
        with transaction.atomic():
            project = Project.objects.select_for_update().get(pk=join_request.project_id)
            if decision == "accept":
                if project.max_members and project.memberships.count() >= project.max_members:
                    messages.error(request, "Kapasitas proyek sudah penuh.")
                    return redirect("project-requests")
                ProjectMember.objects.get_or_create(project=project, user=join_request.requester)
                join_request.status = CollaborationRequest.Status.ACCEPTED
                Notification.objects.create(recipient=join_request.requester, actor=request.user, kind=Notification.Kind.PROJECT_ACCEPTED, message=f"Permintaan bergabung ke {project.title} diterima.", url=f"/projects/{project.slug}/")
            else:
                join_request.status = CollaborationRequest.Status.REJECTED
            join_request.save(update_fields=["status", "updated_at"])
        messages.success(request, "Status permintaan diperbarui.")
        return redirect("project-requests")
    return render(request, "projects/requests.html", {"incoming": incoming, "sent": sent})
