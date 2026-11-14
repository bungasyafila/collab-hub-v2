# Progres

## Implementasi tersedia

- Fondasi Django, SQLite, custom user, design system/template responsif, dan migration.
- Akun, profil, skill, people search, peluang, bookmark, aplikasi, proyek, anggota, permintaan bergabung, tugas, komunitas, pesan, notifikasi.
- Impor CSV dengan preview/konfirmasi, quality pipeline, histori batch/run, dan ekspor agregat skill.
- Dashboard Data Engineering/Data Science dengan Plotly, skill gap, rekomendasi, clustering, team matching, dan baseline evaluation.
- Management command untuk dataset demo sintetis yang diberi label.
- Active state sidebar desktop/mobile mengikuti nama route untuk navigasi utama.
- Halaman rekomendasi memisahkan Opportunity Matching, Team Matching, Skill Matching, dan Skill Gap Analysis.
- Dashboard staff memiliki User/Skill/Recommendation Analytics dan K-Means dengan scatter PCA 2D; clustering hanya memakai mahasiswa.
- Test suite: 53 tes lulus pada pemeriksaan terakhir.

## Lingkungan pemeriksaan

Python 3.12.5 tersedia langsung di `C:\Users\BUNGA SYAFILA\AppData\Local\Programs\Python\Python312\python.exe`. Pada sesi implementasi, `py -3.12` tidak menemukan interpreter, sehingga pemeriksaan memakai `.venv312`. Instalasi pengguna mengikuti README dan dapat memakai Python launcher jika terdaftar.

## Batasan yang diketahui

- Dashboard analitik dibatasi bagi staff; pencocokan tim dibatasi pada pemilik, anggota, atau staff.
- Evaluasi ranking menunggu feedback relevansi eksplisit minimum; klik/simpan/lamaran bukan ground truth.
- Rekomendasi proyek belum memiliki halaman rekomendasi mandiri; proyek mendukung team matching berdasarkan skill requirement.
- Browser visual review, uji aksesibilitas manual, serta verifikasi clean install pada interpreter baru belum dilakukan. Percobaan server lokal pada sesi tool tertahan oleh akses registry Windows/kelangsungan proses, sehingga pemeriksaan dilakukan dengan Django test client.
- Clustering dan metrik rekomendasi secara sengaja menampilkan status belum memadai saat sampel belum memenuhi syarat.

Lihat [docs/TESTING.md](TESTING.md) untuk perintah QA dan cakupan tes.
