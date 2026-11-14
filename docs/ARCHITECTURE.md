# Arsitektur

## Prinsip

- Monolith Django 5.2: URL, views, auth, ORM, forms, admin, dan management commands.
- SQLite untuk pengembangan lokal Windows; migration Django mengatur skema.
- Django Templates untuk HTML, CSS/JavaScript native di `static/`, tanpa build frontend Node.
- Custom user model sejak migration pertama; akses diperiksa melalui autentikasi, role/staff, kepemilikan, keanggotaan, visibilitas, dan ketersediaan.
- Data transaksi menjadi sumber kebenaran analitik. Django ORM menarik data ke service Pandas/NumPy/scikit-learn; Plotly menyajikan chart.

## Domain apps

- `accounts`, `profiles`, `skills`: identitas dan profil akademik.
- `opportunities`, `interactions`, `projects`: peluang, aplikasi/simpan, proyek, kebutuhan skill, anggota, permintaan bergabung, dan tugas.
- `community`, `messaging`, `notifications`: konten sosial, percakapan, dan notifikasi.
- `data_engineering`: ingestion CSV, staging batch, quality/pipeline history, dan management command.
- `recommendations`, `analytics`, `data_science`: event/feedback, dashboard/metadata model, dan services algoritma.

## Aliran permintaan

Browser → URLconf → view/form domain → Django ORM → SQLite → Django Template. Service Python memisahkan pemrosesan CSV, metrik kualitas, rekomendasi, clustering, skill gap, dan matching dari view. Import menjalankan validasi/preview sebelum konfirmasi; management command dapat menjalankan pipeline atau seed demo.

## Operasional dan dependency

Secret dibaca dari `DJANGO_SECRET_KEY`; debug/hosts dikendalikan environment. Form memakai CSRF dan validasi server. Batas ukuran/tipe CSV dan gambar diterapkan. Runtime dependency dicatat dalam `requirements.txt`: Django, Pillow, NumPy, Pandas, SciPy, scikit-learn, dan Plotly. Tidak memakai Chart.js atau framework JS.
