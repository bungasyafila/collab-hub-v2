"""Import the repository's synthetic demo workbook without touching real accounts."""
from datetime import date, datetime, time, timedelta
from pathlib import Path, PurePosixPath
import re
import zipfile
import xml.etree.ElementTree as ET

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from apps.community.models import Comment, Post, Reaction
from apps.messaging.models import Conversation, ConversationMember, Message
from apps.notifications.models import Notification
from apps.opportunities.models import Opportunity
from apps.profiles.models import Profile
from apps.projects.models import Project, ProjectMember, Task
from apps.skills.models import Skill, UserSkill

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "p": "http://schemas.openxmlformats.org/package/2006/relationships"}
REQUIRED = {
    "README": {"Key", "Value"},
    "Students": {"demo_id", "display_name", "university", "program_demo", "bio_demo", "skills_demo", "interests_demo", "is_demo"},
    "SkillsCatalog": {"skill_name", "skill_category", "is_demo_catalog"},
    "Projects": {"project_id", "title", "category", "description", "owner_demo_id", "status_demo", "visibility", "member_limit_demo", "is_demo"},
    "ProjectMembers": {"project_id", "student_demo_id", "membership_role_demo"},
    "Tasks": {"task_id", "project_id", "title", "assignee_demo_id", "status_demo", "priority_demo", "deadline_demo", "is_demo"},
    "Opportunities": {"opportunity_id", "title", "category_demo", "organizer_demo", "description_demo", "location_demo", "deadline_demo", "status_demo", "is_demo"},
    "Teams": {"team_id", "name", "leader_demo_id", "description_demo", "is_demo"},
    "Posts": {"post_id", "author_demo_id", "post_type_demo", "content_demo", "project_id_optional", "tags_demo", "is_demo"},
    "Comments": {"comment_id", "post_id", "author_demo_id", "comment_demo", "is_demo"},
    "Likes": {"post_id", "student_demo_id", "is_demo"},
    "Messages": {"message_id", "sender_demo_id", "recipient_demo_id", "message_demo", "is_demo"},
    "Notifications": {"notification_id", "recipient_demo_id", "type_demo", "message_demo", "is_demo"},
    "AnalyticsSkills": {"student_demo_id", "skill", "synthetic_level", "is_demo"},
}


def _column(cell_ref):
    return sum((ord(char) - 64) * 26 ** index for index, char in enumerate(reversed(re.match(r"[A-Z]+", cell_ref).group()))) - 1


def _read_workbook(path):
    """Read the small XLSX file using the standard library (no runtime dependency)."""
    try:
        with zipfile.ZipFile(path) as archive:
            if sum(item.file_size for item in archive.infolist()) > 25_000_000:
                raise CommandError("Workbook terlalu besar untuk diproses dengan aman.")
            names = set(archive.namelist())
            workbook = ET.fromstring(archive.read("xl/workbook.xml"))
            rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
            targets = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels.findall("p:Relationship", NS)}
            shared = []
            if "xl/sharedStrings.xml" in names:
                root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
                shared = ["".join(part.text or "" for part in item.findall(".//m:t", NS)) for item in root.findall("m:si", NS)]
            sheets = {}
            for sheet in workbook.findall("m:sheets/m:sheet", NS):
                target = targets[sheet.attrib[f"{{{NS['r']}}}id"]]
                member = str(PurePosixPath("xl") / target) if not target.startswith("/") else target.lstrip("/")
                member = str(PurePosixPath(member))
                if member not in names or ".." in PurePosixPath(member).parts:
                    raise CommandError(f"Worksheet tidak valid: {sheet.attrib['name']}.")
                root = ET.fromstring(archive.read(member))
                parsed = []
                for row in root.findall(".//m:sheetData/m:row", NS):
                    values = {}
                    for cell in row.findall("m:c", NS):
                        index = _column(cell.attrib["r"])
                        node = cell.find("m:v", NS)
                        value = "" if node is None else node.text or ""
                        if cell.attrib.get("t") == "s" and value:
                            value = shared[int(value)]
                        elif cell.attrib.get("t") == "inlineStr":
                            value = "".join(part.text or "" for part in cell.findall(".//m:t", NS))
                        values[index] = value.strip() if isinstance(value, str) else value
                    parsed.append((int(row.attrib["r"]), values))
                if not parsed:
                    raise CommandError(f"Worksheet kosong: {sheet.attrib['name']}.")
                header_row, header_cells = parsed[0]
                headers = {index: value for index, value in header_cells.items() if value}
                records = []
                for row_number, cells in parsed[1:]:
                    record = {headers[index]: cells.get(index, "") for index in headers}
                    if any(value not in (None, "") for value in record.values()):
                        records.append((row_number, record))
                sheets[sheet.attrib["name"]] = (set(headers.values()), records)
            return sheets
    except (OSError, KeyError, ValueError, zipfile.BadZipFile, ET.ParseError) as exc:
        raise CommandError(f"Workbook XLSX tidak dapat dibaca: {exc}") from exc


def _date(value):
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        try:
            return date(1899, 12, 30) + timedelta(days=float(value))
        except (ValueError, TypeError):
            return None


class Command(BaseCommand):
    help = "Import data demo sintetis dari collab_hub_demo_seed_data.xlsx secara idempotent."

    def add_arguments(self, parser):
        parser.add_argument("--workbook", default="collab_hub_demo_seed_data.xlsx", help="Path workbook (default di root repository).")

    def handle(self, *args, **options):
        path = Path(options["workbook"])
        if not path.is_absolute():
            path = settings.BASE_DIR / path
        if not path.is_file():
            raise CommandError(f"Workbook tidak ditemukan: {path}")
        sheets = _read_workbook(path)
        missing = set(REQUIRED) - sheets.keys()
        if missing:
            raise CommandError("Sheet wajib tidak ditemukan: " + ", ".join(sorted(missing)))
        for name, required in REQUIRED.items():
            absent = required - sheets[name][0]
            if absent:
                raise CommandError(f"Kolom wajib di {name} tidak ditemukan: {', '.join(sorted(absent))}")

        self.counts, self.issues, self.notes = {}, [], []
        self.data = {name: records for name, (_, records) in sheets.items()}
        self.users, self.projects, self.posts = {}, {}, {}
        with transaction.atomic():
            self._students()
            self._skills()
            self._projects()
            self._teams()
            self._members()
            self._tasks()
            self._opportunities()
            self._posts()
            self._comments_likes()
            self._messages()
            self._notifications()
        for name, count in self.counts.items():
            self.stdout.write(f"{name}: {count['created']} dibuat, {count['updated']} diperbarui, {count['skipped']} dilewati")
        self.stdout.write(self.style.SUCCESS("Import demo selesai dalam satu transaksi."))
        if self.issues:
            self.stdout.write(self.style.WARNING(f"Catatan validasi: {len(self.issues)} baris/relasi tidak diimpor atau disesuaikan."))
            for issue in self.issues[:50]:
                self.stdout.write("- " + issue)
            if len(self.issues) > 50:
                self.stdout.write(f"- {len(self.issues) - 50} catatan tambahan tidak ditampilkan.")
        for note in self.notes:
            self.stdout.write("Catatan pemetaan: " + note)

    def _rows(self, sheet):
        identifiers = {
            "Students": ("demo_id", "display_name"), "Projects": ("project_id", "title", "owner_demo_id"),
            "ProjectMembers": ("project_id", "student_demo_id"), "Tasks": ("task_id", "project_id", "title"),
            "Opportunities": ("opportunity_id", "title"), "Teams": ("team_id", "name", "leader_demo_id"),
            "Posts": ("post_id", "author_demo_id", "content_demo"), "Comments": ("comment_id", "post_id", "author_demo_id", "comment_demo"),
            "Likes": ("post_id", "student_demo_id"), "Messages": ("message_id", "sender_demo_id", "recipient_demo_id", "message_demo"),
            "Notifications": ("notification_id", "recipient_demo_id", "type_demo", "message_demo"), "AnalyticsSkills": ("student_demo_id", "skill"),
        }
        for row_number, row in self.data[sheet]:
            demo_flag = str(row.get("is_demo", "")).casefold()
            if ("is_demo" in row and demo_flag not in {"true", "1", "yes", "y"}) or ("is_demo" not in row and sheet != "ProjectMembers"):
                self.issues.append(f"{sheet} baris {row_number}: is_demo bukan true; dilewati.")
                continue
            missing = [field for field in identifiers.get(sheet, ()) if not str(row.get(field, "")).strip()]
            if missing:
                self.issues.append(f"{sheet} baris {row_number}: kolom identitas kosong ({', '.join(missing)}); dilewati.")
                continue
            yield row_number, row

    def _record(self, key):
        return self.counts.setdefault(key, {"created": 0, "updated": 0, "skipped": 0})

    def _save(self, key, model, lookup, defaults, marker_field=None, marker=None):
        stats = self._record(key)
        obj = model.objects.filter(**lookup).first()
        if obj is not None:
            if marker_field and not str(getattr(obj, marker_field)).startswith(marker):
                stats["skipped"] += 1
                self.issues.append(f"{key} {lookup}: bentrok dengan data non-demo; tidak disentuh.")
                return None
            for field, value in defaults.items():
                setattr(obj, field, value)
            obj.save()
            stats["updated"] += 1
            return obj
        obj = model(**lookup, **defaults)
        obj.save()
        stats["created"] += 1
        return obj

    def _students(self):
        User = get_user_model()
        for rownum, row in self._rows("Students"):
            demo_id = row["demo_id"].strip()
            names = row["display_name"].strip().split()
            username = "xlsx_" + slugify(demo_id).replace("-", "_")[:135]
            email = f"{username}@example.invalid"
            lookup = {"username": username}
            existing = User.objects.filter(**lookup).first()
            email_conflict = User.objects.filter(email__iexact=email).exclude(username=username).exists()
            if email_conflict or (existing and (not existing.is_demo or existing.email != email)):
                self._record("Students")["skipped"] += 1
                self.issues.append(f"Students baris {rownum}: username bertabrakan; pengguna dan relasinya dilewati.")
                continue
            user = self._save("Students", User, lookup, {"email": email, "first_name": names[0] if names else "Demo", "last_name": " ".join(names[1:]), "role": User.Role.STUDENT, "institution": row["university"][:180], "field_of_study": row["program_demo"][:180], "is_demo": True}, "email", email)
            if not user:
                continue
            if not existing:
                user.set_unusable_password()
                user.save(update_fields=["password"])
            profile, _ = Profile.objects.get_or_create(user=user)
            bio = f"[DATA DEMO] Fakultas: {row.get('faculty_demo', '')}; angkatan: {row.get('year_demo', '')}; sumber: {row.get('data_origin', '')}. Atribut sintetis/tidak diverifikasi; nama dapat merujuk orang nyata. {row['bio_demo']}"
            profile.bio = bio[:500]
            profile.interests = row["interests_demo"][:500]
            visibility = row.get("profile_visibility", "public").casefold()
            profile.visibility = {"public": Profile.Visibility.PUBLIC, "public demo": Profile.Visibility.PUBLIC, "members": Profile.Visibility.MEMBERS, "private": Profile.Visibility.PRIVATE}.get(visibility, Profile.Visibility.PUBLIC)
            if visibility not in {"public", "public demo", "members", "private"}:
                self.issues.append(f"Students baris {rownum}: profile_visibility {visibility!r} tidak dikenal; dipetakan ke publik.")
            profile.is_available = row.get("availability_demo", "").casefold() not in {"unavailable", "not available"}
            profile.save()
            self.users[demo_id] = user

    def _skills(self):
        catalog = {}
        for rownum, row in self.data["SkillsCatalog"]:
            if str(row.get("is_demo_catalog", "")).casefold() in {"true", "1", "yes", "y"}:
                if not row.get("skill_name", "").strip():
                    self.issues.append(f"SkillsCatalog baris {rownum}: skill_name kosong; baris dilewati.")
                    continue
                catalog[row["skill_name"].casefold()] = row.get("skill_category", "")
                normalized = " ".join(row["skill_name"].casefold().split())
                if not Skill.objects.filter(normalized_name=normalized).exists():
                    skill = Skill(name=row["skill_name"][:80], category=row.get("skill_category", "")[:80])
                    skill.save()
            else:
                self.issues.append(f"SkillsCatalog baris {rownum}: is_demo_catalog bukan true; tidak dimasukkan ke katalog.")
        levels = {}
        for rownum, row in self._rows("AnalyticsSkills"):
            if row["student_demo_id"] not in self.users:
                self.issues.append(f"AnalyticsSkills baris {rownum}: profil tidak tersedia; proficiency dilewati.")
                continue
            levels.setdefault((row["student_demo_id"], row["skill"].casefold()), row["synthetic_level"])
        for _, row in self._rows("Students"):
            user = self.users.get(row["demo_id"])
            if not user:
                continue
            analytics = [entry for entry in self.data["AnalyticsSkills"] if entry[1].get("student_demo_id") == row["demo_id"]]
            if analytics:
                sample = analytics[0][1]
                for field, source in (("faculty_demo", "faculty_demo"), ("program_demo", "program_demo"), ("interests_demo", "interest_tags")):
                    if sample.get(source, "").strip().casefold() != row.get(field, "").strip().casefold():
                        self.issues.append(f"AnalyticsSkills: {source} tidak konsisten dengan Students.{field} untuk {row['demo_id']}; Students diprioritaskan.")
            names = {item.strip() for item in re.split(r"[;,]", row["skills_demo"]) if item.strip()}
            analytics_names = {skill for (student, skill) in levels if student == row["demo_id"]}
            profile_names = {name.casefold() for name in names}
            if profile_names != analytics_names:
                self.issues.append(f"AnalyticsSkills: daftar skill untuk {row['demo_id']} berbeda dari Students.skills_demo; kedua sumber digabung.")
            for (student, skill_name), level in levels.items():
                if student == row["demo_id"]:
                    names.add(next((name for name in names if name.casefold() == skill_name), skill_name.title()))
            for name in names:
                normalized = " ".join(name.casefold().split())
                category = catalog.get(normalized, "")
                skill = Skill.objects.filter(normalized_name=normalized).first()
                if not skill:
                    skill = Skill(name=name[:80], category=category[:80])
                    skill.save()
                if skill.category and category and skill.category != category:
                    self.issues.append(f"SkillsCatalog: kategori {name!r} berbeda dari skill yang sudah ada; kategori existing dipertahankan.")
                raw = levels.get((row["demo_id"], normalized), "1")
                proficiency = {"1": UserSkill.Proficiency.BEGINNER, "2": UserSkill.Proficiency.INTERMEDIATE, "3": UserSkill.Proficiency.INTERMEDIATE, "4": UserSkill.Proficiency.ADVANCED, "5": UserSkill.Proficiency.EXPERT}.get(str(raw))
                if proficiency is None:
                    self.issues.append(f"AnalyticsSkills: level {raw!r} invalid untuk {row['demo_id']}/{name}; dilewati.")
                    continue
                UserSkill.objects.update_or_create(user=user, skill=skill, defaults={"proficiency": proficiency})
        malformed_names = {
            " ".join(row["skills_demo"][:80].casefold().split())
            for _, row in self.data["Students"]
            if ";" in row.get("skills_demo", "") and str(row.get("is_demo", "")).casefold() in {"true", "1", "yes", "y"}
        }
        for skill in Skill.objects.filter(name__contains=";"):
            if skill.normalized_name not in malformed_names:
                continue
            has_real_user = skill.user_skills.filter(user__is_demo=False).exists()
            has_other_usage = skill.project_requirements.exists() or skill.opportunityskillrequirement_set.exists()
            if has_real_user or has_other_usage:
                skill.user_skills.filter(user__is_demo=True).delete()
                self.issues.append(f"Skill gabungan {skill.name!r} dipertahankan karena memiliki pemakaian di luar user demo.")
            else:
                skill.delete()

    def _projects(self):
        for rownum, row in self._rows("Projects"):
            owner = self.users.get(row["owner_demo_id"])
            if not owner:
                self.issues.append(f"Projects baris {rownum}: owner tidak tersedia; proyek dilewati.")
                continue
            sid = row["project_id"]
            marker = f"xlsx-demo-project-{slugify(sid)}"
            status = {"active": Project.Status.ACTIVE, "completed": Project.Status.COMPLETED, "recruiting": Project.Status.ACTIVE}.get(row["status_demo"].casefold(), Project.Status.PLANNING)
            if row["status_demo"].casefold() not in {"active", "completed", "recruiting", "planning"}:
                self.issues.append(f"Projects baris {rownum}: status {row['status_demo']!r} tidak dikenal; dipetakan ke planning.")
            visibility = Project.Visibility.PRIVATE if row["visibility"].casefold() == "private" else Project.Visibility.PUBLIC
            if row["visibility"].casefold() not in {"private", "public"}:
                self.issues.append(f"Projects baris {rownum}: visibility tidak dikenal; dipetakan ke publik.")
            progress = row.get("progress_demo", "")
            description = f"[DATA DEMO] {row['description']}"
            if progress:
                description += f"\nProgress simulasi (informasi sumber): {progress}"
            created = _date(row.get("created_demo"))
            if row.get("created_demo") and not created:
                description += f"\nLabel waktu workbook: {row['created_demo']}"
                note = "Projects.created_demo berisi label sintetis, bukan tanggal; created_at menggunakan waktu import."
                if note not in self.notes: self.notes.append(note)
            project = self._save("Projects", Project, {"slug": marker}, {"owner": owner, "title": f"[DEMO] {row['title']}"[:180], "category": row["category"][:80], "description": description, "status": status, "visibility": visibility, "max_members": _int_or_none(row.get("member_limit_demo"))}, "title", "[DEMO]")
            if project:
                if created:
                    Project.objects.filter(pk=project.pk).update(created_at=timezone.make_aware(datetime.combine(created, time.min), timezone.get_current_timezone()))
                self.projects[sid] = project
                ProjectMember.objects.update_or_create(project=project, user=owner, defaults={"role": ProjectMember.Role.OWNER})

    def _teams(self):
        for rownum, row in self._rows("Teams"):
            leader = self.users.get(row["leader_demo_id"])
            if not leader:
                self.issues.append(f"Teams baris {rownum}: leader tidak tersedia; team workspace dilewati.")
                continue
            marker = f"xlsx-demo-team-{slugify(row['team_id'])}"
            project = self._save("Teams as Project workspace", Project, {"slug": marker}, {"owner": leader, "title": f"[DEMO TEAM] {row['name']}"[:180], "category": "Team", "description": f"[DATA DEMO] {row['description_demo']}", "status": Project.Status.ACTIVE, "visibility": Project.Visibility.PUBLIC}, "title", "[DEMO TEAM]")
            if project:
                self.projects[row["team_id"]] = project
                ProjectMember.objects.update_or_create(project=project, user=leader, defaults={"role": ProjectMember.Role.OWNER})

    def _members(self):
        for rownum, row in self._rows("ProjectMembers"):
            project, user = self.projects.get(row["project_id"]), self.users.get(row["student_demo_id"])
            if not project or not user:
                self.issues.append(f"ProjectMembers baris {rownum}: proyek/pengguna tidak tersedia; dilewati.")
                continue
            role_value = row["membership_role_demo"].casefold()
            role = ProjectMember.Role.OWNER if "owner" in role_value or "leader" in role_value or role_value == "lead" else ProjectMember.Role.MEMBER
            if role_value not in {"owner", "leader", "lead", "member"} and "owner" not in role_value and "leader" not in role_value:
                self.issues.append(f"ProjectMembers baris {rownum}: role {role_value!r} tidak dikenal; dipetakan ke member.")
            membership, created = ProjectMember.objects.get_or_create(project=project, user=user, defaults={"role": role})
            if not created and membership.role != role:
                membership.role = role
                membership.save(update_fields=["role"])
            joined = _date(row.get("joined_demo"))
            if joined:
                ProjectMember.objects.filter(pk=membership.pk).update(joined_at=timezone.make_aware(datetime.combine(joined, time.min), timezone.get_current_timezone()))
            elif row.get("joined_demo"):
                note = "ProjectMembers.joined_demo berisi label sintetis, bukan tanggal; joined_at menggunakan waktu import."
                if note not in self.notes: self.notes.append(note)

    def _tasks(self):
        for rownum, row in self._rows("Tasks"):
            project = self.projects.get(row["project_id"])
            due = _date(row.get("deadline_demo"))
            if not project or not due:
                self.issues.append(f"Tasks baris {rownum}: proyek/tenggat invalid; task dilewati.")
                continue
            task_id = row["task_id"]
            marker = f"[DEMO {task_id}]"
            assignee_id = row.get("assignee_demo_id", "")
            assignee = self.users.get(assignee_id)
            if assignee_id and not assignee:
                self.issues.append(f"Tasks baris {rownum}: assignee tidak tersedia; task diimpor tanpa assignee.")
            status = {"todo": Task.Status.TODO, "in_progress": Task.Status.IN_PROGRESS, "done": Task.Status.DONE}.get(row["status_demo"].casefold())
            if not status:
                self.issues.append(f"Tasks baris {rownum}: status tidak dikenal; task dilewati.")
                continue
            task = Task.objects.filter(project=project, title__startswith=marker).first()
            defaults = {"title": f"{marker} {row['title']}"[:180], "description": f"[DEMO priority: {row['priority_demo']}]", "assignee": assignee, "status": status, "due_date": due}
            if task:
                for field, value in defaults.items(): setattr(task, field, value)
                task.save()
                self._record("Tasks")["updated"] += 1
            else:
                task = Task.objects.create(project=project, **defaults)
                self._record("Tasks")["created"] += 1

    def _opportunities(self):
        for rownum, row in self._rows("Opportunities"):
            deadline = _date(row.get("deadline_demo"))
            if not deadline:
                self.issues.append(f"Opportunities baris {rownum}: tanggal tenggat invalid; dilewati.")
                continue
            category = {"competition": Opportunity.Category.COMPETITION, "scholarship": Opportunity.Category.SCHOLARSHIP, "internship": Opportunity.Category.INTERNSHIP, "research": Opportunity.Category.RESEARCH}.get(row["category_demo"].casefold(), Opportunity.Category.OTHER)
            if category == Opportunity.Category.OTHER and row["category_demo"].casefold() not in {"other", "lainnya"}:
                self.issues.append(f"Opportunities baris {rownum}: kategori {row['category_demo']!r} dipetakan ke OTHER.")
            expired = deadline < timezone.localdate()
            if expired:
                self.issues.append(f"Opportunities baris {rownum}: tenggat lewat; status disimpan CLOSED.")
            source_status = row["status_demo"].casefold()
            if source_status not in {"open", "closed", "archived"}:
                self.issues.append(f"Opportunities baris {rownum}: status {source_status!r} tidak dikenal; disimpan OPEN selama tenggat belum lewat.")
            marker = f"xlsx-demo-opportunity-{slugify(row['opportunity_id'])}"
            description = f"[DATA DEMO] {row['description_demo']}\n\nDataset simulasi; bukan pengumuman resmi. URL sumber tidak disediakan workbook."
            status = Opportunity.Status.CLOSED if expired or source_status == "closed" else Opportunity.Status.ARCHIVED if source_status == "archived" else Opportunity.Status.OPEN
            self._save("Opportunities", Opportunity, {"slug": marker}, {"title": f"[DEMO] {row['title']}"[:180], "category": category, "organization": row["organizer_demo"][:180], "location": row["location_demo"][:160], "summary": row["description_demo"][:300] or "Peluang simulasi untuk demo.", "description": description, "eligibility": "Data demonstrasi; bukan pengumuman nyata.", "deadline": deadline, "source_name": "Workbook demo (URL sumber tidak tersedia)", "source_url": f"https://example.invalid/demo/{slugify(row['opportunity_id'])}", "status": status}, "title", "[DEMO]")

    def _posts(self):
        types = {"dataset sharing": Post.Type.RESEARCH, "research idea": Post.Type.RESEARCH, "recruitment": Post.Type.TEAM, "project showcase": Post.Type.SHOWCASE, "achievement": Post.Type.SHOWCASE}
        for rownum, row in self._rows("Posts"):
            author = self.users.get(row["author_demo_id"])
            if not author:
                self.issues.append(f"Posts baris {rownum}: author tidak tersedia; dilewati.")
                continue
            marker = f"[DEMO {row['post_id']}]"
            linked_project = self.projects.get(row.get("project_id_optional"))
            content = f"{marker} {row['content_demo']}"
            if row.get("tags_demo"):
                content += f"\n\nTag simulasi: {row['tags_demo']}"
            if linked_project:
                content += f"\nKonteks proyek: {linked_project.title}"
            elif row.get("project_id_optional"):
                self.issues.append(f"Posts baris {rownum}: project_id_optional tidak terpetakan; teks konten tetap diimpor tanpa tautan.")
            lookup = {"author": author, "content__startswith": marker}
            source_type = row["post_type_demo"].casefold()
            if source_type not in types and source_type not in {"community announcement", "learning note", "career discussion", "question", "event recap"}:
                self.issues.append(f"Posts baris {rownum}: tipe {source_type!r} dipetakan ke GENERAL.")
            defaults = {"post_type": types.get(source_type, Post.Type.GENERAL), "content": content[:5000]}
            obj = Post.objects.filter(**lookup).first()
            if obj:
                for field, value in defaults.items(): setattr(obj, field, value)
                obj.save()
                self._record("Posts")["updated"] += 1
            else:
                Post.objects.create(author=author, **defaults)
                self._record("Posts")["created"] += 1
            post = Post.objects.get(**lookup)
            created = _date(row.get("created_demo"))
            if created:
                Post.objects.filter(pk=post.pk).update(created_at=timezone.make_aware(datetime.combine(created, time.min), timezone.get_current_timezone()))
            elif row.get("created_demo"):
                note = "Posts.created_demo berisi label sintetis, bukan tanggal; created_at menggunakan waktu import."
                if note not in self.notes: self.notes.append(note)
            self.posts[row["post_id"]] = post

    def _comments_likes(self):
        for rownum, row in self._rows("Comments"):
            post, author = self.posts.get(row["post_id"]), self.users.get(row["author_demo_id"])
            if not post or not author:
                self.issues.append(f"Comments baris {rownum}: post/author tidak tersedia; dilewati.")
                continue
            marker = f"[DEMO {row['comment_id']}]"
            content = f"{marker} {row['comment_demo']}"[:2000]
            obj = Comment.objects.filter(post=post, author=author, content__startswith=marker).first()
            if obj:
                obj.content = content; obj.save(update_fields=["content", "updated_at"]); self._record("Comments")["updated"] += 1
            else:
                Comment.objects.create(post=post, author=author, content=content); self._record("Comments")["created"] += 1
        for rownum, row in self._rows("Likes"):
            post, user = self.posts.get(row["post_id"]), self.users.get(row["student_demo_id"])
            if not post or not user:
                self.issues.append(f"Likes baris {rownum}: post/pengguna tidak tersedia; dilewati.")
                continue
            Reaction.objects.get_or_create(post=post, user=user, kind=Reaction.Kind.LIKE)

    def _messages(self):
        pairs = {}
        for rownum, row in self._rows("Messages"):
            sender, recipient = self.users.get(row["sender_demo_id"]), self.users.get(row["recipient_demo_id"])
            if not sender or not recipient or sender == recipient:
                self.issues.append(f"Messages baris {rownum}: pengirim/penerima invalid; dilewati.")
                continue
            pair = sorted((sender.pk, recipient.pk))
            conv = pairs.get(tuple(pair))
            if not conv:
                key = ":".join(map(str, pair))
                conv = Conversation.objects.filter(direct_key=key).first()
                if conv and not conv.title.startswith("[DEMO]"):
                    self.issues.append(f"Messages baris {rownum}: percakapan pasangan sudah nyata; pesan demo dilewati.")
                    continue
                if not conv:
                    conv = Conversation.objects.create(direct_key=key, title="[DEMO] Percakapan simulasi")
                for member in (sender, recipient):
                    ConversationMember.objects.get_or_create(conversation=conv, user=member)
                pairs[tuple(pair)] = conv
            marker = f"[DEMO {row['message_id']}]"
            message = Message.objects.filter(conversation=conv, content__startswith=marker).first()
            content = f"{marker} {row['message_demo']}"[:4000]
            if message:
                message.sender, message.content = sender, content
                message.save(update_fields=["sender", "content"]); self._record("Messages")["updated"] += 1
            else:
                Message.objects.create(conversation=conv, sender=sender, content=content); self._record("Messages")["created"] += 1

    def _notifications(self):
        kinds = {"like": Notification.Kind.POST_REACTION, "comment": Notification.Kind.POST_COMMENT, "opportunity": Notification.Kind.APPLICATION, "team_request": Notification.Kind.PROJECT_REQUEST, "project_invite": Notification.Kind.PROJECT_REQUEST, "task_assigned": Notification.Kind.PROJECT_REQUEST}
        for rownum, row in self._rows("Notifications"):
            recipient = self.users.get(row["recipient_demo_id"])
            if not recipient:
                self.issues.append(f"Notifications baris {rownum}: recipient tidak tersedia; dilewati.")
                continue
            source_type = row["type_demo"].casefold()
            kind = kinds.get(source_type)
            if not kind:
                self.issues.append(f"Notifications baris {rownum}: tipe {source_type!r} tak dikenal; dilewati.")
                continue
            marker = f"[DEMO {row['notification_id']} · {source_type}]"
            lookup = {"recipient": recipient, "message__startswith": marker}
            defaults = {"kind": kind, "message": f"{marker} {row['message_demo']}"[:300], "url": "/community/" if source_type in {"like", "comment"} else "/opportunities/" if source_type == "opportunity" else "/projects/"}
            obj = Notification.objects.filter(**lookup).first()
            if obj:
                for field, value in defaults.items(): setattr(obj, field, value)
                obj.save(); self._record("Notifications")["updated"] += 1
            else:
                Notification.objects.create(recipient=recipient, **defaults); self._record("Notifications")["created"] += 1


def _int_or_none(value):
    try:
        number = int(float(value))
        return number if 0 < number <= 32767 else None
    except (ValueError, TypeError):
        return None
