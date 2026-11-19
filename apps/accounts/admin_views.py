from functools import wraps

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render

from .admin_forms import ManagedAccountForm

User = get_user_model()


def superuser_required(view):
    @wraps(view)
    @login_required
    def wrapped(request, *args, **kwargs):
        if not request.user.is_superuser:
            return HttpResponseForbidden("Halaman manajemen akun hanya tersedia bagi administrator.")
        return view(request, *args, **kwargs)
    return wrapped


@superuser_required
def user_management(request):
    users = User.objects.all().order_by("username")
    query = request.GET.get("q", "").strip()
    role = request.GET.get("role", "")
    status = request.GET.get("status", "")
    if query:
        users = users.filter(Q(username__icontains=query) | Q(first_name__icontains=query) | Q(last_name__icontains=query))
    if role in User.Role.values:
        users = users.filter(role=role)
    if status == "active":
        users = users.filter(is_active=True)
    elif status == "inactive":
        users = users.filter(is_active=False)
    page = Paginator(users.select_related("profile"), 25).get_page(request.GET.get("page"))
    return render(request, "accounts/user_management.html", {
        "page": page, "query": query, "selected_role": role, "selected_status": status,
        "roles": User.Role.choices,
        "active_user_count": User.objects.filter(is_active=True).count(),
    })


@superuser_required
def user_management_detail(request, user_id):
    account = get_object_or_404(
        User.objects.select_related("profile")
        .prefetch_related("user_skills__skill", "project_memberships__project", "owned_projects"),
        pk=user_id,
    )
    projects = {membership.project_id: {"project": membership.project, "role": membership.get_role_display()} for membership in account.project_memberships.all()}
    for project in account.owned_projects.all():
        projects.setdefault(project.pk, {"project": project, "role": "Pemilik"})
    return render(request, "accounts/user_management_detail.html", {"account": account, "project_rows": list(projects.values())})


@superuser_required
def user_management_edit(request, user_id):
    account = get_object_or_404(User, pk=user_id)
    form = ManagedAccountForm(request.POST or None, instance=account, current_admin=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Informasi dan status akun berhasil diperbarui.")
        return redirect("user-management-detail", user_id=account.pk)
    return render(request, "accounts/user_management_edit.html", {"account": account, "form": form})
