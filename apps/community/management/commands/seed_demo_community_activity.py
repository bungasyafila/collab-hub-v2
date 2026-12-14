"""Seed clearly labeled, repeatable community activity for demo analytics accounts."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.community.models import Comment, Post, Reaction


POSTS = [
    (Post.Type.RESEARCH, "Kami sedang menyusun kajian kecil tentang pemanfaatan AI untuk membantu umpan balik belajar. Ada yang pernah mencoba evaluasi bersama dosen dan mahasiswa?\n\n— Aktivitas simulasi Collab Hub"),
    (Post.Type.TEAM, "Tim riset lingkungan kami membuka ruang untuk satu kolaborator yang tertarik pada pemetaan kualitas air dan visualisasi data. Mari bertukar ide di ruang proyek.\n\n— Aktivitas simulasi Collab Hub"),
    (Post.Type.SHOWCASE, "Berbagi prototipe awal dashboard literasi kesehatan kampus. Fokus iterasi kali ini: bahasa yang mudah dipahami dan aksesibilitas untuk pembaca layar.\n\n— Aktivitas simulasi Collab Hub"),
    (Post.Type.GENERAL, "Apa kebiasaan sederhana yang paling membantu menjaga konsistensi kerja kelompok selama satu semester? Kami sedang mengumpulkan praktik baik untuk komunitas.\n\n— Aktivitas simulasi Collab Hub"),
    (Post.Type.PROJECT, "Pembaruan tim: tahap wawancara untuk proyek kebun pangan kampus selesai. Minggu ini kami merangkum pola kebutuhan dan menyiapkan sesi validasi temuan.\n\n— Aktivitas simulasi Collab Hub"),
    (Post.Type.RESEARCH, "Kami membandingkan beberapa metode visualisasi untuk data kualitas udara di sekitar kampus. Menurut teman-teman, kapan peta lebih informatif daripada grafik deret waktu?\n\n— Aktivitas simulasi Collab Hub"),
    (Post.Type.TEAM, "Sedang mencari rekan dari bidang komunikasi sains untuk membantu menyusun materi publik dari hasil riset energi terbarukan. Terbuka untuk kolaborasi lintas jurusan.\n\n— Aktivitas simulasi Collab Hub"),
    (Post.Type.GENERAL, "Catatan diskusi pekan ini: pembagian tugas paling efektif ketika definisi selesai disepakati bersama, bukan hanya daftar aktivitas. Apa cara tim kalian menyamakan ekspektasi?\n\n— Aktivitas simulasi Collab Hub"),
    (Post.Type.SHOWCASE, "Kami merapikan kumpulan data terbuka tentang keanekaragaman hayati menjadi katalog kecil yang bisa dipakai untuk latihan analisis. Masukan soal struktur metadata sangat diterima.\n\n— Aktivitas simulasi Collab Hub"),
    (Post.Type.PROJECT, "Pembaruan proyek edukasi digital: pengujian awal menunjukkan instruksi singkat lebih mudah diikuti. Kami akan melanjutkan dengan uji akses pada perangkat berlayar kecil.\n\n— Aktivitas simulasi Collab Hub"),
    (Post.Type.RESEARCH, "Ada rekomendasi bacaan pengantar tentang etika penggunaan data mahasiswa dalam riset pendidikan? Kami ingin menyusun panduan diskusi yang kontekstual.\n\n— Aktivitas simulasi Collab Hub"),
    (Post.Type.GENERAL, "Sesi berbagi lintas bidang minggu ini mempertemukan statistika, desain, dan kesehatan masyarakat. Banyak pertanyaan bagus muncul ketika temuan diterjemahkan ke konteks pengguna.\n\n— Aktivitas simulasi Collab Hub"),
    (Post.Type.TEAM, "Kelompok pemetaan akses ruang belajar sedang mencari masukan tentang metode observasi partisipatif. Pengalaman dari organisasi atau komunitas kampus akan sangat membantu.\n\n— Aktivitas simulasi Collab Hub"),
    (Post.Type.SHOWCASE, "Versi terbaru ringkasan riset kami sudah memakai visualisasi yang lebih ramah warna dan deskripsi teks untuk setiap diagram. Senang menerima umpan balik sebelum dipresentasikan.\n\n— Aktivitas simulasi Collab Hub"),
    (Post.Type.PROJECT, "Pembaruan tim biomaterial: rancangan eksperimen sudah ditinjau bersama dan daftar kebutuhan laboratorium sedang dirapikan. Langkah berikutnya adalah dokumentasi protokol.\n\n— Aktivitas simulasi Collab Hub"),
    (Post.Type.RESEARCH, "Kami tertarik mempelajari hubungan ruang hijau dan kenyamanan belajar di area kampus. Sedang mencari referensi instrumen survei yang ringkas dan etis.\n\n— Aktivitas simulasi Collab Hub"),
    (Post.Type.GENERAL, "Terima kasih untuk semua yang berbagi metode pencatatan progres. Kami mencoba check-in mingguan singkat dan agenda yang dibagikan sebelum rapat agar diskusi lebih fokus.\n\n— Aktivitas simulasi Collab Hub"),
    (Post.Type.TEAM, "Kolaborasi baru sedang dibentuk untuk mengembangkan modul pengenalan open science bagi mahasiswa tahun pertama. Kami menyambut ide materi dan aktivitas belajar.\n\n— Aktivitas simulasi Collab Hub"),
]

COMMENTS = [
    "Menarik, kami pernah memakai pendekatan serupa. Akan saya bagikan catatan metodenya.",
    "Setuju, kolaborasi lintas bidang membantu melihat kebutuhan pengguna lebih jelas.",
    "Boleh ikut diskusi berikutnya? Topik ini relevan dengan proyek yang sedang kami rintis.",
]


class Command(BaseCommand):
    help = "Seed repeatable demo posts, comments, and reactions using synthetic demo accounts."

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        demo_users = list(User.objects.filter(
            is_demo=True, username__startswith="ch_demo_analytics_"
        ).order_by("username"))
        if len(demo_users) < 6:
            self.stdout.write(self.style.WARNING(
                "Belum cukup akun demo analytics. Jalankan seed_demo_analytics_users terlebih dahulu."
            ))
            return

        created_posts = created_comments = created_reactions = 0
        now = timezone.now()
        for index, (post_type, content) in enumerate(POSTS):
            author = demo_users[(index * 5) % len(demo_users)]
            post, was_created = Post.objects.get_or_create(
                author=author,
                content=content,
                defaults={"post_type": post_type},
            )
            if was_created:
                created_posts += 1
            elif post.post_type != post_type:
                post.post_type = post_type
                post.save(update_fields=["post_type"])
            Post.objects.filter(pk=post.pk).update(
                created_at=now - timedelta(days=(index * 5) % 21, hours=(index * 7) % 24)
            )

            for reply_index, reply_content in enumerate(COMMENTS):
                commenter = demo_users[(index * 5 + reply_index + 1) % len(demo_users)]
                comment, comment_created = Comment.objects.get_or_create(
                    post=post,
                    author=commenter,
                    content=f"{reply_content} (simulasi)",
                )
                if comment_created:
                    created_comments += 1
                Comment.objects.filter(pk=comment.pk).update(
                    created_at=now - timedelta(days=(index * 5) % 21, hours=(index + reply_index * 2) % 24)
                )

            for reaction_index in range(4):
                reactor = demo_users[(index * 5 + reaction_index + 4) % len(demo_users)]
                if reactor.pk == author.pk:
                    reactor = demo_users[(index * 5 + reaction_index + 5) % len(demo_users)]
                _, reaction_created = Reaction.objects.get_or_create(
                    post=post,
                    user=reactor,
                    kind=Reaction.Kind.LIKE,
                )
                created_reactions += int(reaction_created)

        self.stdout.write(self.style.SUCCESS(
            f"Aktivitas komunitas demo siap: {created_posts} postingan, "
            f"{created_comments} komentar, {created_reactions} reaksi baru."
        ))
