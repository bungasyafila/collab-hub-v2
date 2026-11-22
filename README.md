# COLLAB HUB

Platform kolaborasi akademik untuk menemukan rekan, peluang, proyek, dan aktivitas komunitas. Aplikasi menggunakan monolith Django, SQLite, Django Templates, dan algoritma Data Science yang membaca data aplikasi.

## Persyaratan

- Windows 10/11, PowerShell, Python 3.12
- Dependency Python tercatat di `requirements.txt`

## Menjalankan secara lokal

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
$env:DJANGO_SECRET_KEY = python -c "import secrets; print(secrets.token_urlsafe(48))"
$env:DJANGO_DEBUG = "True"
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Jika `py -3.12` tidak menemukan interpreter, buat venv menggunakan executable Python 3.12 yang terpasang, misalnya `& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m venv .venv`, lalu lanjutkan dengan perintah aktivasi di atas.

Buka `http://127.0.0.1:8000/`. SQLite dibuat melalui migration. Jika PowerShell memblokir aktivasi venv, jalankan `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` pada sesi tersebut.

## Data demonstrasi sintetis

Workbook sumber `collab_hub_demo_seed_data.xlsx` harus berada di root repository. Setelah migration, jalankan:

```powershell
python manage.py seed_demo_data
```

Opsional, berikan path workbook lain dengan `python manage.py seed_demo_data --workbook .\path\file.xlsx`. Import memakai Python standard library (tidak memerlukan paket Excel tambahan), memvalidasi sheet/kolom sebelum menulis, dan menjalankan perubahan dalam satu transaksi. Perintah aman dijalankan ulang: setiap record memakai ID/marker deterministik dan hanya record demo yang dikelola importer yang diperbarui. Baris invalid atau relasi yang tidak tersedia dilaporkan; konflik username dengan akun nyata dilewati. Jangan menghapus data hasil import secara manual karena pengguna nyata mungkin sudah berinteraksi dengan konten demo.

Semua akun dibuat sebagai `is_demo=True`, memakai email pada domain reserved `.invalid`, tanpa password yang dapat dipakai, dan login menolak akun demo. Profil dan konten diberi label `[DATA DEMO]`/`[DEMO]`; profil menjelaskan bahwa nama dapat merujuk orang nyata sedangkan atribut sintetis dan tidak diverifikasi. Workbook README menyatakan jangan mengimpor student ID atau membuat kredensial. Data demo bukan pengguna/lowongan nyata dan tidak memiliki badge verifikasi.

Workbook menjadi sumber utama. Teams dipetakan menjadi workspace Project karena model Team terpisah tidak tersedia. Progress proyek disimpan sebagai keterangan teks; prioritas task sebagai keterangan deskripsi. Kolom `created_demo` dan `joined_demo` berisi label sintetis, bukan tanggal, sehingga timestamp database memakai waktu import. Kategori peluang yang tidak didukung menjadi `OTHER`; peluang dengan deadline lampau ditutup. URL sumber memakai domain `.invalid` karena workbook tidak menyediakannya. Sheet AnalyticsSkills dipakai untuk keterampilan/proficiency pengguna, bukan diimpor sebagai hasil analitik tersendiri. Importer tidak membuat lamaran, bookmark, atau skor rekomendasi yang tidak ada pada workbook.

## Data Engineering dan Data Science

- Administrator dapat melihat `/data-engineering/`, mengimpor CSV skill/peluang melalui preview dan konfirmasi, menjalankan pemeriksaan kualitas, melihat histori batch/pipeline, serta mengekspor agregat skill.
- Pipeline kualitas dapat dijalankan lewat dashboard atau `python manage.py run_data_pipeline`.
- Dashboard Data Science ada di `/analytics/`; rekomendasi personal ada di `/recommendations/`. Skill gap, ranking rekomendasi, clustering, dan pencocokan tim dihitung dari SQLite. K-Means dan evaluasi rekomendasi menyatakan data belum memadai bila ambang minimum belum terpenuhi.
- Dashboard menandai bila data sintetis demo berada di database.

## Pemeriksaan

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

## Dokumentasi

- [Feature parity](docs/FEATURE_PARITY.md)
- [Arsitektur](docs/ARCHITECTURE.md)
- [Rancangan database](docs/DATABASE_DESIGN.md)
- [Data Engineering](docs/DATA_ENGINEERING.md)
- [Data Science](docs/DATA_SCIENCE.md)
- [Pengujian](docs/TESTING.md)
- [Progres dan batasan](docs/PROGRESS.md)
