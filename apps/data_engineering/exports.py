import json
from datetime import date, datetime

from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from apps.accounts.models import User
from apps.community.models import Comment, Post, Reaction
from apps.interactions.models import SavedOpportunity
from apps.messaging.models import Conversation, ConversationMember, Message
from apps.notifications.models import Notification
from apps.opportunities.models import Opportunity, OpportunityApplication, OpportunitySkillRequirement
from apps.profiles.models import Achievement, PortfolioItem, Profile
from apps.projects.models import CollaborationRequest, Project, ProjectMember, ProjectSkillRequirement, Task
from apps.recommendations.models import RecommendationEvent, RecommendationFeedback
from apps.skills.models import Skill, UserSkill
from .models import ImportBatch, PipelineRun


def skill_export_rows():
    rows = []
    for skill in Skill.objects.order_by("name"):
        supply = UserSkill.objects.filter(skill=skill).count()
        opportunity_demand = OpportunitySkillRequirement.objects.filter(skill=skill, opportunity__status="open").count()
        project_demand = ProjectSkillRequirement.objects.filter(skill=skill, project__status__in=["planning", "active"]).count()
        rows.append((skill.name, supply, opportunity_demand, project_demand, opportunity_demand + project_demand))
    return rows


def _excel_value(value):
    if isinstance(value, (dict, list, tuple, set)):
        return json.dumps(value if not isinstance(value, set) else sorted(value), ensure_ascii=False, sort_keys=True)
    if isinstance(value, datetime) and timezone.is_aware(value):
        return timezone.localtime(value).replace(tzinfo=None)
    return value


def _append_excel_row(worksheet, values):
    row_number = worksheet.max_row + 1
    for column_number, original_value in enumerate(values, start=1):
        value = _excel_value(original_value)
        cell = worksheet.cell(row=row_number, column=column_number, value=value)
        if isinstance(value, str):
            cell.data_type = "s"
        elif isinstance(value, datetime):
            cell.number_format = "dd/mm/yyyy hh:mm"
        elif isinstance(value, date):
            cell.number_format = "dd/mm/yyyy"


def _format_worksheet(worksheet):
    header_fill = PatternFill("solid", fgColor="3157EF")
    for cell in worksheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    worksheet.freeze_panes = "A2"
    if worksheet.max_row > 1:
        worksheet.auto_filter.ref = worksheet.dimensions
    for column_cells in worksheet.columns:
        column_letter = get_column_letter(column_cells[0].column)
        maximum = max((len(str(cell.value or "")) for cell in column_cells), default=0)
        worksheet.column_dimensions[column_letter].width = min(max(maximum + 2, 14), 48)


def _add_table(workbook, title, headers, rows, empty_message):
    worksheet = workbook.create_sheet(title)
    worksheet.append(headers)
    row_count = 0
    for row in rows:
        _append_excel_row(worksheet, row)
        row_count += 1
    if not row_count:
        _append_excel_row(worksheet, [empty_message])
    _format_worksheet(worksheet)
    return worksheet


def _username(user):
    return user.username if user else ""


def build_quality_workbook():
    workbook = Workbook()
    quality_sheet = workbook.active
    quality_sheet.title = "Kualitas Terbaru"
    quality_sheet.append(["Dataset", "Jumlah Catatan", "Skor Kualitas (%)", "Metrik", "Nilai", "Pipeline", "Status", "Mulai", "Selesai"])

    latest_run = PipelineRun.objects.prefetch_related("quality_results").first()
    if latest_run:
        results = list(latest_run.quality_results.all())
        if results:
            for result in results:
                metrics = result.metrics or {}
                metric_rows = sorted(metrics.items()) or [("", "")]
                for metric_name, metric_value in metric_rows:
                    _append_excel_row(quality_sheet, [
                        result.dataset.upper(), result.record_count, result.score, metric_name, metric_value,
                        latest_run.name, latest_run.get_status_display(), latest_run.started_at, latest_run.ended_at,
                    ])
        else:
            _append_excel_row(quality_sheet, ["Belum ada hasil kualitas untuk pipeline terakhir", "", "", "", "", latest_run.name, latest_run.get_status_display(), latest_run.started_at, latest_run.ended_at])
    else:
        _append_excel_row(quality_sheet, ["Belum ada hasil pipeline kualitas data"])
    _format_worksheet(quality_sheet)

    pipeline_rows = (
        [run.name, run.get_status_display(), run.started_at, run.ended_at, run.input_rows, run.output_rows, run.rejected_rows, run.error_message]
        for run in PipelineRun.objects.all()
    )
    _add_table(workbook, "Riwayat Pipeline", ["Nama", "Status", "Mulai", "Selesai", "Input", "Lolos", "Ditolak", "Pesan Error"], pipeline_rows, "Belum ada riwayat pipeline")

    import_rows = (
        [batch.source_filename, batch.get_target_display(), batch.get_status_display(), batch.input_rows, batch.accepted_rows, batch.rejected_rows, batch.created_at, batch.completed_at]
        for batch in ImportBatch.objects.all()
    )
    _add_table(workbook, "Riwayat Impor", ["Nama File", "Target", "Status", "Input", "Diterima", "Ditolak", "Dibuat", "Selesai"], import_rows, "Belum ada riwayat impor")

    _add_table(workbook, "Analitik Skill", ["Skill", "Pasokan Profil", "Permintaan Peluang", "Permintaan Proyek", "Total Permintaan"], skill_export_rows(), "Belum ada data skill")
    return workbook


def build_user_data_workbook():
    workbook = Workbook()
    workbook.remove(workbook.active)

    users = User.objects.prefetch_related("groups__permissions__content_type", "user_permissions__content_type").order_by("pk")

    def account_rows():
        for user in users:
            groups = sorted(group.name for group in user.groups.all())
            permissions = {
                f"{permission.content_type.app_label}.{permission.codename}"
                for permission in [*user.user_permissions.all(), *(permission for group in user.groups.all() for permission in group.permissions.all())]
            }
            yield [
                user.pk, user.username, user.first_name, user.last_name, user.email, user.get_role_display(),
                user.institution, user.field_of_study, user.is_demo, user.is_active, user.is_staff,
                user.is_superuser, user.last_login, user.date_joined, ", ".join(groups), ", ".join(sorted(permissions)),
            ]

    _add_table(workbook, "Akun", ["User ID", "Username", "Nama Depan", "Nama Belakang", "Email", "Peran", "Institusi", "Bidang Studi", "Akun Demo", "Aktif", "Staff", "Superuser", "Login Terakhir", "Dibuat", "Grup", "Permission"], account_rows(), "Belum ada pengguna")

    _add_table(workbook, "Profil", ["User ID", "Username", "Bio", "Minat", "Lokasi", "Path Avatar", "Visibilitas", "Tersedia untuk Kolaborasi", "Diperbarui"], (
        [profile.user_id, profile.user.username, profile.bio, profile.interests, profile.location, profile.avatar.name if profile.avatar else "", profile.get_visibility_display(), profile.is_available, profile.updated_at]
        for profile in Profile.objects.select_related("user").order_by("user_id")
    ), "Belum ada profil")

    _add_table(workbook, "Skill Pengguna", ["User ID", "Username", "Skill", "Kategori", "Proficiency", "Bukti URL", "Dibuat"], (
        [item.user_id, item.user.username, item.skill.name, item.skill.category, item.get_proficiency_display(), item.evidence_url, item.created_at]
        for item in UserSkill.objects.select_related("user", "skill").order_by("user_id", "skill__name")
    ), "Belum ada skill pengguna")

    _add_table(workbook, "Portofolio", ["User ID", "Username", "Judul", "Deskripsi", "Peran", "URL", "Mulai", "Selesai", "Dibuat"], (
        [item.user_id, item.user.username, item.title, item.description, item.role, item.url, item.start_date, item.end_date, item.created_at]
        for item in PortfolioItem.objects.select_related("user").order_by("user_id", "pk")
    ), "Belum ada item portofolio")

    _add_table(workbook, "Pencapaian", ["User ID", "Username", "Judul", "Penerbit", "Tanggal Diberikan", "URL Bukti"], (
        [item.user_id, item.user.username, item.title, item.issuer, item.awarded_on, item.proof_url]
        for item in Achievement.objects.select_related("user").order_by("user_id", "pk")
    ), "Belum ada pencapaian")

    _add_table(workbook, "Proyek", ["Project ID", "Pemilik User ID", "Pemilik", "Judul", "Slug", "Kategori", "Deskripsi", "Kebutuhan Tim", "Status", "Visibilitas", "Kapasitas", "Deadline", "Peluang Pendanaan ID", "Dibuat", "Diperbarui"], (
        [item.pk, item.owner_id, item.owner.username, item.title, item.slug, item.category, item.description, item.team_needs, item.get_status_display(), item.get_visibility_display(), item.max_members, item.deadline, item.funding_opportunity_id, item.created_at, item.updated_at]
        for item in Project.objects.select_related("owner").order_by("pk")
    ), "Belum ada proyek")

    _add_table(workbook, "Anggota Proyek", ["Project ID", "Judul Proyek", "Pemilik User ID", "User ID", "Username", "Peran", "Bergabung"], (
        [item.project_id, item.project.title, item.project.owner_id, item.user_id, item.user.username, item.get_role_display(), item.joined_at]
        for item in ProjectMember.objects.select_related("project", "project__owner", "user").order_by("project_id", "user_id")
    ), "Belum ada anggota proyek")

    _add_table(workbook, "Permintaan Proyek", ["Request ID", "Project ID", "Judul Proyek", "Pemilik User ID", "Requester User ID", "Requester", "Pesan", "Status", "Dibuat", "Diperbarui"], (
        [item.pk, item.project_id, item.project.title, item.project.owner_id, item.requester_id, item.requester.username, item.message, item.get_status_display(), item.created_at, item.updated_at]
        for item in CollaborationRequest.objects.select_related("project", "requester").order_by("pk")
    ), "Belum ada permintaan proyek")

    _add_table(workbook, "Tugas Proyek", ["Task ID", "Project ID", "Judul Proyek", "Pemilik User ID", "Assignee User ID", "Assignee", "Judul Tugas", "Deskripsi", "Status", "Deadline", "Dibuat", "Diperbarui"], (
        [item.pk, item.project_id, item.project.title, item.project.owner_id, item.assignee_id, _username(item.assignee), item.title, item.description, item.get_status_display(), item.due_date, item.created_at, item.updated_at]
        for item in Task.objects.select_related("project", "assignee").order_by("project_id", "pk")
    ), "Belum ada tugas proyek")

    _add_table(workbook, "Skill Proyek", ["Project ID", "Judul Proyek", "Pemilik User ID", "Skill", "Wajib"], (
        [item.project_id, item.project.title, item.project.owner_id, item.skill.name, item.is_required]
        for item in ProjectSkillRequirement.objects.select_related("project", "skill").order_by("project_id", "skill__name")
    ), "Belum ada kebutuhan skill proyek")

    _add_table(workbook, "Peluang", ["Opportunity ID", "Pemilik User ID", "Pemilik", "Judul", "Slug", "Kategori", "Penyelenggara", "Lokasi", "Ringkasan", "Deskripsi", "Persyaratan", "Manfaat", "Pendanaan", "Deadline", "Sumber", "URL Sumber", "Status", "Dibuat", "Diperbarui"], (
        [item.pk, item.owner_id, _username(item.owner), item.title, item.slug, item.get_category_display(), item.organization, item.location, item.summary, item.description, item.eligibility, item.benefits, item.funding_amount, item.deadline, item.source_name, item.source_url, item.get_status_display(), item.created_at, item.updated_at]
        for item in Opportunity.objects.select_related("owner").order_by("pk")
    ), "Belum ada peluang")

    _add_table(workbook, "Skill Peluang", ["Opportunity ID", "Judul Peluang", "Pemilik User ID", "Skill", "Wajib", "Proficiency Minimum"], (
        [item.opportunity_id, item.opportunity.title, item.opportunity.owner_id, item.skill.name, item.is_required, item.minimum_proficiency]
        for item in OpportunitySkillRequirement.objects.select_related("opportunity", "skill").order_by("opportunity_id", "skill__name")
    ), "Belum ada kebutuhan skill peluang")

    _add_table(workbook, "Lamaran Peluang", ["Application ID", "User ID", "Username", "Opportunity ID", "Judul Peluang", "Pesan", "Status", "Dibuat", "Diperbarui"], (
        [item.pk, item.applicant_id, item.applicant.username, item.opportunity_id, item.opportunity.title, item.message, item.get_status_display(), item.created_at, item.updated_at]
        for item in OpportunityApplication.objects.select_related("applicant", "opportunity").order_by("pk")
    ), "Belum ada lamaran peluang")

    _add_table(workbook, "Peluang Tersimpan", ["User ID", "Username", "Opportunity ID", "Judul Peluang", "Disimpan"], (
        [item.user_id, item.user.username, item.opportunity_id, item.opportunity.title, item.saved_at]
        for item in SavedOpportunity.objects.select_related("user", "opportunity").order_by("pk")
    ), "Belum ada peluang tersimpan")

    _add_table(workbook, "Postingan", ["Post ID", "User ID", "Username", "Jenis", "Konten", "Path Gambar", "Dibuat", "Diperbarui"], (
        [item.pk, item.author_id, item.author.username, item.get_post_type_display(), item.content, item.image.name if item.image else "", item.created_at, item.updated_at]
        for item in Post.objects.select_related("author").order_by("pk")
    ), "Belum ada postingan")

    _add_table(workbook, "Komentar", ["Comment ID", "User ID", "Username", "Post ID", "Parent Comment ID", "Konten", "Dibuat", "Diperbarui"], (
        [item.pk, item.author_id, item.author.username, item.post_id, item.parent_id, item.content, item.created_at, item.updated_at]
        for item in Comment.objects.select_related("author", "post").order_by("pk")
    ), "Belum ada komentar")

    _add_table(workbook, "Reaksi", ["Reaction ID", "User ID", "Username", "Post ID", "Jenis", "Dibuat"], (
        [item.pk, item.user_id, item.user.username, item.post_id, item.get_kind_display(), item.created_at]
        for item in Reaction.objects.select_related("user").order_by("pk")
    ), "Belum ada reaksi")

    _add_table(workbook, "Notifikasi", ["Notification ID", "Penerima User ID", "Penerima", "Actor User ID", "Actor", "Jenis", "Pesan", "URL", "Dibuat", "Dibaca"], (
        [item.pk, item.recipient_id, item.recipient.username, item.actor_id, _username(item.actor), item.get_kind_display(), item.message, item.url, item.created_at, item.read_at]
        for item in Notification.objects.select_related("recipient", "actor").order_by("pk")
    ), "Belum ada notifikasi")

    _add_table(workbook, "Event Rekomendasi", ["Event ID", "User ID", "Username", "Jenis Target", "Target ID", "Nama Target", "URL Target", "Peringkat", "Skor", "Alasan", "Versi Fitur", "Hasil", "Dibuat", "Interaksi"], (
        [item.pk, item.user_id, item.user.username, item.get_target_kind_display(), item.target_id, item.target_label, item.target_url, item.rank, item.score, item.reasons, item.feature_version, item.get_outcome_display(), item.created_at, item.interacted_at]
        for item in RecommendationEvent.objects.select_related("user").order_by("pk")
    ), "Belum ada event rekomendasi")

    _add_table(workbook, "Feedback Rekomendasi", ["Feedback ID", "User ID", "Username", "Jenis Target", "Target ID", "Relevan", "Komentar", "Dibuat"], (
        [item.pk, item.user_id, item.user.username, item.get_target_kind_display(), item.target_id, item.is_relevant, item.comment, item.created_at]
        for item in RecommendationFeedback.objects.select_related("user").order_by("pk")
    ), "Belum ada feedback rekomendasi")

    _add_table(workbook, "Percakapan", ["Conversation ID", "Judul", "Grup", "Dibuat", "Diperbarui"], (
        [item.pk, item.title, item.is_group, item.created_at, item.updated_at]
        for item in Conversation.objects.order_by("pk")
    ), "Belum ada percakapan")

    _add_table(workbook, "Anggota Percakapan", ["Conversation ID", "Judul Percakapan", "User ID", "Username", "Bergabung", "Terakhir Dibaca"], (
        [item.conversation_id, item.conversation.title, item.user_id, item.user.username, item.joined_at, item.last_read_at]
        for item in ConversationMember.objects.select_related("conversation", "user").order_by("conversation_id", "user_id")
    ), "Belum ada anggota percakapan")

    _add_table(workbook, "Pesan", ["Message ID", "Conversation ID", "Pengirim User ID", "Pengirim", "Isi Pesan", "Dikirim"], (
        [item.pk, item.conversation_id, item.sender_id, item.sender.username, item.content, item.created_at]
        for item in Message.objects.select_related("sender").order_by("pk")
    ), "Belum ada pesan")

    return workbook
