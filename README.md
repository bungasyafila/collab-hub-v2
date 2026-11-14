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

Setelah migration, jalankan `python manage.py seed_demo_data`. Perintah ini membuat profil mahasiswa/dosen, skill, peluang, proyek, anggota/tugas, lamaran, posting, komentar, reaksi, dan bookmark sintetis yang ditandai sebagai demo. Perintah aman dijalankan ulang. Akun bernama `demo.student1`, `demo.student2`, `demo.student3`, `demo.student4`, dan `demo.lecturer1`; password acak bersama untuk akun baru dicetak satu kali di terminal lokal. Simpan password tersebut secara lokal. Perintah tidak mengubah password akun demo yang sudah ada. Data ini tidak mewakili pengguna nyata.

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
