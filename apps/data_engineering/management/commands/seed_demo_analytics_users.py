"""Create deterministic, non-authenticatable demo people for admin analytics."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.profiles.models import PortfolioItem, Profile
from apps.skills.models import Skill, UserSkill


STUDIES = [
    "Informatika", "Sistem Informasi", "Teknik Lingkungan", "Biologi",
    "Desain Komunikasi Visual", "Ilmu Komunikasi", "Teknik Industri",
    "Statistika", "Pendidikan", "Kesehatan Masyarakat",
]
INTERESTS = [
    "AI untuk pendidikan, riset kolaboratif", "energi bersih, analisis data",
    "kesehatan digital, desain inklusif", "literasi digital, komunitas kampus",
    "pangan berkelanjutan, machine learning", "edutech, pengalaman pengguna",
    "kota cerdas, pemetaan partisipatif", "bioinformatika, open science",
]
SKILL_SETS = [
    ("Python", "Analisis Data", "Machine Learning"),
    ("Desain UI/UX", "Figma", "Riset Pengguna"),
    ("Penulisan Akademik", "Manajemen Proyek", "Presentasi"),
    ("JavaScript", "Pengembangan Web", "Git"),
    ("Statistika", "R", "Visualisasi Data"),
    ("Komunikasi", "Public Speaking", "Kolaborasi Tim"),
    ("GIS", "Penginderaan Jauh", "Analisis Data"),
    ("Literature Review", "Metodologi Riset", "Penulisan Akademik"),
]
FIRST_NAMES = ["Alya", "Bima", "Citra", "Daffa", "Eka", "Farah", "Galih", "Hana", "Iqbal", "Jihan", "Kirana", "Luthfi", "Maya", "Naufal", "Olin", "Putra", "Qori", "Raka", "Salma", "Tegar", "Uma", "Vina", "Wahyu", "Yasmin", "Zidan"]
LAST_NAMES = ["Pratama", "Lestari", "Wijaya", "Permata", "Kusuma", "Nugraha", "Safitri", "Hidayat", "Ramadhan", "Anggraini", "Mahendra", "Utami"]
LECTURER_AREAS = ["Sains Data", "Sistem Informasi", "Pendidikan", "Bioteknologi", "Desain Interaksi", "Kesehatan Digital", "Teknik Lingkungan", "Komunikasi Sains"]


class Command(BaseCommand):
    help = "Seed 72 demo students and 16 demo lecturers for admin analytics (no usable passwords)."

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        now = timezone.now()
        created = updated = skipped = 0
        for index in range(88):
            lecturer = index >= 72
            sequence = index - 72 if lecturer else index
            role = User.Role.LECTURER if lecturer else User.Role.STUDENT
            username = f"ch_demo_analytics_{'d' if lecturer else 'm'}_{sequence + 1:03d}"
            email = f"{username}@example.invalid"
            first = FIRST_NAMES[(sequence * 3 + index) % len(FIRST_NAMES)]
            last = LAST_NAMES[(sequence * 7 + index) % len(LAST_NAMES)]
            study = LECTURER_AREAS[sequence % len(LECTURER_AREAS)] if lecturer else STUDIES[sequence % len(STUDIES)]
            existing = User.objects.filter(username=username).first()
            if existing and not existing.is_demo:
                skipped += 1
                continue
            email_conflicts = User.objects.filter(email=email)
            if existing:
                email_conflicts = email_conflicts.exclude(pk=existing.pk)
            if email_conflicts.exists():
                skipped += 1
                continue
            defaults = {
                "email": email,
                "first_name": first,
                "last_name": last,
                "role": role,
                "institution": "Universitas Demo Nusantara",
                "field_of_study": study,
                "is_demo": True,
                "is_active": True,
            }
            user, was_created = User.objects.get_or_create(username=username, defaults=defaults)
            if was_created:
                user.set_unusable_password()
                user.save(update_fields=["password"])
                created += 1
            else:
                updated += 1
                # Only rows carrying our marker are maintained by this command.
                for field, value in defaults.items():
                    setattr(user, field, value)
                user.set_unusable_password()
                user.save(update_fields=[*defaults.keys(), "password"])

            days_ago = (sequence * 37 + index * 11) % 210
            User.objects.filter(pk=user.pk).update(date_joined=now - timedelta(days=days_ago))
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.bio = (
                f"{study} {'dosen' if lecturer else 'mahasiswa'} yang tertarik pada kolaborasi "
                "lintas disiplin dan riset terbuka."
            )
            profile.interests = INTERESTS[(sequence + index) % len(INTERESTS)]
            profile.is_available = True
            profile.visibility = Profile.Visibility.PUBLIC
            profile.save(update_fields=["bio", "interests", "is_available", "visibility", "updated_at"])

            for skill_name in SKILL_SETS[(sequence + index) % len(SKILL_SETS)]:
                skill, _ = Skill.objects.get_or_create(name=skill_name)
                UserSkill.objects.get_or_create(
                    user=user,
                    skill=skill,
                    defaults={"proficiency": UserSkill.Proficiency.INTERMEDIATE},
                )
            if sequence % 3 == 0:
                title = f"{study} — portofolio kolaborasi demo {sequence + 1:03d}"
                PortfolioItem.objects.get_or_create(
                    user=user,
                    title=title,
                    defaults={
                        "description": "Contoh portofolio sintetis untuk demonstrasi analitik Collab Hub.",
                        "role": "Kolaborator demo",
                    },
                )

        self.stdout.write(self.style.SUCCESS(
            f"Demo analytics selesai: {created} akun baru, {updated} akun demo diperbarui, {skipped} konflik dilewati. "
            "Semua akun memakai password unusable; tidak ada kredensial login demo."
        ))
