"""Create a small, explicitly labelled and repeatable local demo dataset."""
import secrets
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from apps.community.models import Comment, Post, Reaction
from apps.interactions.models import SavedOpportunity
from apps.opportunities.models import Opportunity, OpportunityApplication
from apps.projects.models import Project, ProjectMember, ProjectSkillRequirement, Task
from apps.skills.models import Skill, UserSkill


class Command(BaseCommand):
    help = "Create repeatable synthetic COLLAB HUB records marked as demo data."

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        password = secrets.token_urlsafe(18)
        definitions = [
            ("demo2.student1", "Alya Putri", User.Role.STUDENT, "Informatika", "Universitas Contoh"),
            ("demo2.student2", "Bima Pratama", User.Role.STUDENT, "Desain Komunikasi Visual", "Universitas Contoh"),
            ("demo2.student3", "Citra Maharani", User.Role.STUDENT, "Statistika", "Universitas Contoh"),
            ("demo2.student4", "Dimas Saputra", User.Role.STUDENT, "Sistem Informasi", "Universitas Contoh"),
            ("demo2.lecturer1", "Dr. Ratna Wibowo", User.Role.LECTURER, "Informatika", "Universitas Contoh"),
            ]
        users = []
        for username, full_name, role, field, institution in definitions:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"email": f"{username.replace('.', '')}@example.test", "first_name": full_name.split()[0], "last_name": " ".join(full_name.split()[1:]), "role": role, "field_of_study": field, "institution": institution, "is_demo": True},
            )
            if created:
                user.set_password(password)
                user.save(update_fields=["password"])
            elif not user.is_demo:
                raise ValueError(f"Username {username} sudah digunakan oleh akun non-demo.")
            profile = user.profile
            profile.bio = f"Profil sintetis untuk demonstrasi COLLAB HUB. Bidang: {field}."
            profile.interests = {"Informatika": "machine learning, sistem web", "Desain Komunikasi Visual": "UI design, aksesibilitas", "Statistika": "analisis data, machine learning", "Sistem Informasi": "produk digital, basis data"}.get(field, "riset terapan, kolaborasi akademik")
            profile.is_available = True
            profile.save()
            users.append(user)

        skill_data = [("Python", "Data"), ("Machine Learning", "Data"), ("Analisis Data", "Data"), ("UI Design", "Desain"), ("Django", "Engineering"), ("Statistika", "Data")]
        skills = {}
        for name, category in skill_data:
            skill, _ = Skill.objects.get_or_create(normalized_name=" ".join(name.casefold().split()), defaults={"name": name, "category": category})
            skills[name] = skill
        assignments = [["Python", "Django"], ["UI Design"], ["Analisis Data", "Statistika"], ["Python", "Machine Learning"], ["Statistika", "Machine Learning"]]
        for user, names in zip(users, assignments):
            for name in names:
                UserSkill.objects.get_or_create(user=user, skill=skills[name], defaults={"proficiency": UserSkill.Proficiency.ADVANCED})

        opportunities = []
        opportunity_data = [
            ("Kompetisi Inovasi Kampus", Opportunity.Category.COMPETITION, ["Python", "UI Design"]),
            ("Riset Analisis Data Pendidikan", Opportunity.Category.RESEARCH, ["Analisis Data", "Statistika"]),
            ("Proyek Prototipe Kolaborasi", Opportunity.Category.OTHER, ["Django", "UI Design"]),
        ]
        for index, (title, category, required) in enumerate(opportunity_data):
            opportunity, _ = Opportunity.objects.get_or_create(
                slug=slugify(title),
                defaults={"owner": users[4], "title": title, "category": category, "organization": "Pusat Inovasi Universitas Contoh", "summary": "Peluang sintetis untuk demonstrasi pencarian dan rekomendasi.", "description": "Dataset demo ini menunjukkan alur peluang akademik; detailnya bukan pengumuman nyata.", "eligibility": "Mahasiswa aktif", "deadline": timezone.localdate() + timedelta(days=30 + index * 15), "source_name": "COLLAB HUB Demo", "source_url": f"https://example.test/demo-opportunity-{index + 1}", "status": Opportunity.Status.OPEN},
            )
            opportunity.skills.add(*(skills[name] for name in required))
            opportunities.append(opportunity)
        OpportunityApplication.objects.get_or_create(opportunity=opportunities[0], applicant=users[0], defaults={"message": "Lamaran sintetis untuk menguji alur demo."})
        SavedOpportunity.objects.get_or_create(user=users[1], opportunity=opportunities[1])

        project, _ = Project.objects.get_or_create(slug="demo-riset-kolaboratif", defaults={"owner": users[4], "title": "Riset Kolaboratif Pembelajaran", "category": "Riset", "description": "Proyek sintetis untuk demonstrasi tim dan kebutuhan keterampilan.", "status": Project.Status.ACTIVE, "max_members": 5, "deadline": timezone.localdate() + timedelta(days=60)})
        ProjectMember.objects.get_or_create(project=project, user=users[4], defaults={"role": ProjectMember.Role.OWNER})
        ProjectMember.objects.get_or_create(project=project, user=users[2], defaults={"role": ProjectMember.Role.MEMBER})
        ProjectSkillRequirement.objects.get_or_create(project=project, skill=skills["Analisis Data"])
        ProjectSkillRequirement.objects.get_or_create(project=project, skill=skills["Python"])
        Task.objects.get_or_create(project=project, title="Menyiapkan data demonstrasi", defaults={"assignee": users[2], "due_date": timezone.localdate() + timedelta(days=14)})

        post, _ = Post.objects.get_or_create(author=users[0], content="[DATA DEMO] Kami sedang mencari kolaborator untuk prototipe analisis pembelajaran.", defaults={"post_type": Post.Type.TEAM})
        Comment.objects.get_or_create(post=post, author=users[1], content="Saya tertarik membantu bagian desain.")
        Reaction.objects.get_or_create(post=post, user=users[1], kind=Reaction.Kind.SUPPORT)

        self.stdout.write(self.style.SUCCESS("Data demo berhasil disiapkan. Semua akun dan konten sintetis ditandai sebagai demo."))
        self.stdout.write("Nama pengguna demo: " + ", ".join(username for username, *_ in definitions))
        self.stdout.write(f"Password bersama akun yang baru dibuat (tampilkan hanya di terminal lokal): {password}")
        self.stdout.write("Jika semua akun sudah pernah dibuat, password yang dicetak tidak mengubah password lama; atur ulang lewat admin.")
