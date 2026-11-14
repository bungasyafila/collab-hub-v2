# Audit feature parity

Status versi lama diverifikasi dengan membaca route, komponen, schema, dan migration di `D:\Git\collab-hub`. Repository itu hanya digunakan sebagai referensi baca-saja. Fitur baru bukan berarti fitur tersebut ada pada versi lama.

| Area versi lama | Halaman/alur terverifikasi | Status rebuild Django |
|---|---|---|
| Kerangka aplikasi | Beranda, sidebar, pencarian global, navigasi mobile | Diimplementasikan dengan Django Templates dan navigasi responsive |
| Akun | Login, registrasi, logout, sesi | Diimplementasikan; password hashing Django, CSRF, logout POST, profil staff/user |
| Profil | Lihat/edit profil, skills, portofolio; detail orang | Diimplementasikan; foto profil, akademik, minat, proficiency, portfolio/achievement, visibility |
| People discovery | Pencarian, filter fakultas/skill, kartu profil | Diimplementasikan; filter skill dan visibilitas |
| Peluang | Daftar/detail, kategori/status, simpan/tersimpan; API create | Diimplementasikan sebagai daftar/detail/search/filter, create/edit pemilik, bookmark, lamaran dan pengelolaan pemilik |
| Proyek | Daftar/detail, create/edit, permintaan bergabung, anggota, tugas, cover | Daftar/detail/form, permintaan, pengelolaan anggota, skills, tasks dan progress tersedia; sebagian tampilan cover lama tidak dibawa |
| Komunitas | Feed, create/edit/delete, gambar, komentar/balasan | Diimplementasikan dengan posting, komentar bertingkat, reaksi, edit/hapus milik sendiri, dan moderasi dasar |
| Messaging | Inbox, percakapan, pesan | Diimplementasikan untuk percakapan langsung/grup; pesan dibatasi ke anggota |
| Notifikasi | Daftar, mark as read, aktivitas domain | Diimplementasikan untuk aktivitas domain dan unread count |
| Data Engineering | Tidak terverifikasi sebagai alur aktif di source lama | Fitur baru: import CSV skill/peluang, validasi/preview/konfirmasi, pipeline quality, run history, export agregat |
| Data Science | Tidak terverifikasi sebagai alur aktif di source lama | Fitur baru: skill gap, rekomendasi, evaluasi feedback, clustering bersyarat, team matching, Plotly dashboard |

## Identitas visual

Source lama menggunakan sidebar navy, aksen ungu/cyan, latar terang, kartu rounded, pencarian header, dan navigasi bawah mobile. Prompt rebuild menetapkan Soft UI dengan cobalt `#0759DC`, sky `#5598F5`, mist `#C5CCD5`, ivory `#F4F0E8`, charcoal `#30343A`, sehingga token baru mengikuti spesifikasi tersebut dan mempertahankan pola navigasi yang terverifikasi.

## Batas verifikasi

Audit source lama tidak mencakup walkthrough browser seluruh halaman. Rebuild memiliki automated tests untuk flow/domain penting; visual review browser manual belum dilakukan. Detail alur fitur yang tidak dapat dipastikan dari source lama mengikuti implementasi Django saat ini.
