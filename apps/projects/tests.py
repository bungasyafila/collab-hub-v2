from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.notifications.models import Notification
from apps.skills.models import Skill
from .models import CollaborationRequest, Project, ProjectMember, Task


class ProjectFlowTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", email="owner@example.test", password="safe-pass-123")
        self.member = User.objects.create_user(username="member", email="member@example.test", password="safe-pass-123")
        self.project = Project.objects.create(owner=self.owner, title="Tim Riset", slug="tim-riset", description="Proyek kampus.", max_members=2, deadline=timezone.localdate() + timedelta(days=20))
        ProjectMember.objects.create(project=self.project, user=self.owner, role=ProjectMember.Role.OWNER)

    def test_create_project_makes_owner_a_member(self):
        self.client.force_login(self.owner)
        python_skill = Skill.objects.create(name="Python")
        data_skill = Skill.objects.create(name="Analisis Data")
        response = self.client.post(reverse("project-create"), {"title": "Produk Baru", "category": "Riset", "description": "Buat produk akademik.", "status": Project.Status.PLANNING, "visibility": Project.Visibility.PUBLIC, "max_members": "4", "deadline": "", "skills": [python_skill.pk, data_skill.pk]})
        project = Project.objects.get(title="Produk Baru")
        self.assertRedirects(response, reverse("project-detail", args=[project.slug]))
        self.assertTrue(ProjectMember.objects.filter(project=project, user=self.owner, role=ProjectMember.Role.OWNER).exists())
        self.assertSetEqual(set(project.skills.values_list("name", flat=True)), {"Python", "Analisis Data"})

    def test_join_request_owner_acceptance_adds_member_and_notifies(self):
        self.client.force_login(self.member)
        response = self.client.post(reverse("project-detail", args=[self.project.slug]), {"action": "join", "message": "Saya tertarik."})
        self.assertRedirects(response, reverse("project-detail", args=[self.project.slug]))
        join_request = CollaborationRequest.objects.get(project=self.project, requester=self.member)
        self.client.force_login(self.owner)
        response = self.client.post(reverse("project-requests"), {"request_id": join_request.pk, "decision": "accept"})
        self.assertRedirects(response, reverse("project-requests"))
        join_request.refresh_from_db()
        self.assertEqual(join_request.status, CollaborationRequest.Status.ACCEPTED)
        self.assertTrue(ProjectMember.objects.filter(project=self.project, user=self.member).exists())
        self.assertTrue(Notification.objects.filter(recipient=self.member, kind=Notification.Kind.PROJECT_ACCEPTED).exists())

    def test_private_project_is_not_visible_to_strangers(self):
        self.project.visibility = Project.Visibility.PRIVATE
        self.project.save()
        response = self.client.get(reverse("project-detail", args=[self.project.slug]))
        self.assertEqual(response.status_code, 403)

    def test_stranger_cannot_accept_project_request(self):
        stranger = User.objects.create_user(username="stranger", email="stranger@example.test", password="safe-pass-123")
        join_request = CollaborationRequest.objects.create(project=self.project, requester=self.member)
        self.client.force_login(stranger)
        response = self.client.post(reverse("project-requests"), {"request_id": join_request.pk, "decision": "accept"})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(ProjectMember.objects.filter(project=self.project, user=self.member).exists())

    def test_task_status_can_be_changed_by_assignee_but_not_another_member(self):
        ProjectMember.objects.create(project=self.project, user=self.member)
        task = Task.objects.create(project=self.project, title="Analisis awal", assignee=self.member)
        self.client.force_login(self.owner)
        response = self.client.post(reverse("task-status", args=[self.project.slug, task.pk]), {"status": Task.Status.IN_PROGRESS})
        self.assertRedirects(response, reverse("project-detail", args=[self.project.slug]))
        task.refresh_from_db()
        self.assertEqual(task.status, Task.Status.IN_PROGRESS)

        other = User.objects.create_user(username="other", email="other@example.test", password="safe-pass-123")
        ProjectMember.objects.create(project=self.project, user=other)
        self.client.force_login(other)
        response = self.client.post(reverse("task-status", args=[self.project.slug, task.pk]), {"status": Task.Status.DONE})
        self.assertEqual(response.status_code, 403)
