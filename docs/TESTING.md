# Pengujian

Jalankan perintah berikut dari PowerShell pada root project setelah mengaktifkan virtual environment dan mengatur `DJANGO_SECRET_KEY`.

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

Suite Django mencakup autentikasi dan izin, profil/visibilitas, peluang/aplikasi, proyek/tim/tugas, komunitas, pesan/notifikasi, impor CSV/pipeline kualitas, serta service Data Science (cold start, filter privasi rekomendasi, skill gap, team matching, batas data K-Means, dan evaluasi feedback). Jalankan `python manage.py run_data_pipeline` untuk pemeriksaan operasional lokal. Django menggunakan database test sementara; perintah test tidak menghapus database development.

Pemeriksaan UI manual/browser dan review responsive visual belum tercatat selesai. Periksa desktop dan ukuran layar mobile sebelum rilis demo.
