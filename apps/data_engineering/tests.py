from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from io import StringIO
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.data_engineering.models import DataQualityResult, ImportBatch, PipelineRun
from apps.data_engineering.services import import_staged_rows, parse_csv_upload, run_quality_pipeline
from apps.opportunities.models import Opportunity
from apps.skills.models import Skill


class DataEngineeringTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(username="admin", email="admin@example.test", password="safe-admin-pass-123")
        self.member = User.objects.create_user(username="member", email="member@example.test", password="safe-member-pass-123")

    def test_skill_csv_validation_deduplicates_and_reports_invalid_rows(self):
        upload = SimpleUploadedFile("skills.csv", b"name,category\nPython,Programming\npython,Programming\n,Data\n")
        result = parse_csv_upload(upload, ImportBatch.Target.SKILLS)
        self.assertEqual(result["input_rows"], 3)
        self.assertEqual(len(result["accepted"]), 1)
        self.assertEqual(len(result["errors"]), 2)

    def test_confirmed_skill_import_writes_to_database_and_clears_staging(self):
        batch = ImportBatch.objects.create(owner=self.admin, source_filename="skills.csv", target=ImportBatch.Target.SKILLS, accepted_rows=1, staged_rows=[{"name": "Python", "category": "Programming"}])
        self.assertEqual(import_staged_rows(batch), 1)
        self.assertTrue(Skill.objects.filter(normalized_name="python", category="Programming").exists())
        batch.refresh_from_db()
        self.assertEqual(batch.status, ImportBatch.Status.COMPLETED)
        self.assertEqual(batch.staged_rows, [])

    def test_opportunity_import_validates_deadline_and_creates_record(self):
        deadline = (timezone.localdate() + timedelta(days=10)).isoformat()
        upload = SimpleUploadedFile("opportunities.csv", f"title,category,organization,summary,description,deadline,source_name,source_url\nKompetisi Data,Kompetisi,Kampus,Analisis data,Kompetisi terbuka,{deadline},Panitia,https://example.test/opportunity\n".encode())
        result = parse_csv_upload(upload, ImportBatch.Target.OPPORTUNITIES)
        batch = ImportBatch.objects.create(owner=self.admin, source_filename=upload.name, target=ImportBatch.Target.OPPORTUNITIES, accepted_rows=1, staged_rows=result["accepted"])
        self.assertEqual(import_staged_rows(batch), 1)
        self.assertTrue(Opportunity.objects.filter(title="Kompetisi Data", status=Opportunity.Status.OPEN).exists())

    def test_student_lecturer_and_staff_cannot_access_admin_data_tools(self):
        lecturer = User.objects.create_user(username="lecturer", email="lecturer@example.test", password="safe-lecturer-pass-123", role=User.Role.LECTURER)
        staff = User.objects.create_user(username="staff", email="staff@example.test", password="safe-staff-pass-123", is_staff=True)
        for user in [self.member, lecturer, staff]:
            self.client.force_login(user)
            self.assertEqual(self.client.get(reverse("data-engineering-dashboard")).status_code, 403)
            self.assertEqual(self.client.get(reverse("data-imports")).status_code, 403)
            self.assertEqual(self.client.post(reverse("data-pipeline-run")).status_code, 403)

    def test_admin_dashboard_and_manual_pipeline_flow(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("data-engineering-dashboard")).status_code, 200)
        response = self.client.post(reverse("data-pipeline-run"))
        self.assertRedirects(response, reverse("data-engineering-dashboard"))
        self.assertEqual(PipelineRun.objects.count(), 1)
        self.assertEqual(PipelineRun.objects.get().status, PipelineRun.Status.SUCCEEDED)

    def test_admin_csv_preview_and_confirm_flow(self):
        self.client.force_login(self.admin)
        upload = SimpleUploadedFile("skills.csv", b"name,category\nPython,Programming\n")
        response = self.client.post(reverse("data-imports"), {"target": "skills", "csv_file": upload})
        self.assertEqual(response.status_code, 200)
        batch = ImportBatch.objects.get()
        self.assertContains(response, "Konfirmasi impor 1 baris")
        response = self.client.post(reverse("data-import-confirm", args=[batch.pk]))
        self.assertRedirects(response, reverse("data-imports"))
        self.assertTrue(Skill.objects.filter(normalized_name="python").exists())

    def test_quality_pipeline_persists_actual_dataset_results(self):
        Skill.objects.create(name="Python")
        run = run_quality_pipeline()
        self.assertEqual(run.status, PipelineRun.Status.SUCCEEDED)
        self.assertEqual(DataQualityResult.objects.filter(run=run).count(), 3)
        self.assertEqual(run.metrics["totals"]["users"], 2)
        self.assertEqual(run.metrics["totals"]["skills"], 1)

    def test_demo_seed_is_repeatable_and_marks_synthetic_accounts(self):
        call_command("seed_demo_data", stdout=StringIO())
        initial_user_count = User.objects.count()
        call_command("seed_demo_data", stdout=StringIO())
        self.assertEqual(User.objects.count(), initial_user_count)
        self.assertEqual(User.objects.filter(is_demo=True).count(), 250)
        self.assertEqual(User.objects.filter(is_demo=True, password__startswith="!").count(), 250)
        self.assertTrue(Opportunity.objects.filter(title__startswith="[DEMO] ").exists())
