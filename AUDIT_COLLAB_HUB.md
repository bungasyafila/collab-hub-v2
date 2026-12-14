# Audit Dokumentasi Proyek Collab Hub

**Nama resmi:** Collab Hub  
**Jenis dokumen:** Audit dokumentasi teknis berbasis source code  
**Tanggal penyusunan:** 5 Desember 2026  
**Ruang lingkup:** Isi repository saat audit; tidak mencakup pengujian, benchmark, audit keamanan, atau verifikasi deployment langsung.

## Catatan metodologis

Dokumen ini disusun dengan membaca kode aplikasi, konfigurasi, template, aset, migrasi, dan dokumentasi repository. Klaim fitur mengacu pada implementasi yang ditemukan, bukan pada target pengembangan semata. Database dan berkas `.env` tidak diperiksa untuk menghindari pencantuman data operasional; nilai environment variable tidak ditampilkan. Kode test yang sudah ada hanya diperlakukan sebagai berkas repository, tidak dijalankan.

Path bukti di bawah relatif terhadap root repository. `AUDIT_COLLAB_HUB.md` menggunakan nama resmi **Collab Hub**; nama deployment pada konfigurasi yang ada tetap dicatat sebagaimana tertulis di berkas sumber.

## 1. Identitas proyek

### 1.1 Deskripsi dan latar belakang

Collab Hub adalah aplikasi web kolaborasi akademik untuk mempertemukan mahasiswa dan dosen dengan rekan, proyek, peluang akademik, serta aktivitas komunitas berdasarkan profil, minat, dan keterampilan. Konteks repository menjelaskan kebutuhan untuk memudahkan civitas akademika menemukan peluang dan anggota tim yang sesuai, serta memusatkan aktivitas kolaborasi dalam satu aplikasi. Permasalahan tersebut adalah konteks/tujuan desain proyek, bukan hasil studi kebutuhan pengguna yang dibuktikan oleh source.

Deskripsi proyek dan tujuan pembangunan ulang berbasis Django tercantum di `README.md` dan `AGENTS.md`. Implementasi URL, halaman utama, dan navigasi dapat ditelusuri di `config/urls.py`, `apps/core/views.py`, serta `templates/base.html`.

### 1.2 Tujuan, manfaat, pengguna, dan ruang lingkup

| Aspek | Dokumentasi berbasis repository | Bukti |
|---|---|---|
| Tujuan | Menyediakan ruang terpusat untuk profil akademik, pencarian rekan, peluang, proyek/tim, diskusi, dan pesan; memanfaatkan data aktivitas untuk analitik dan rekomendasi. | `README.md`; `templates/base.html`; `apps/core/views.py` |
| Manfaat yang dituju | Membantu pengguna menemukan kecocokan skill, mengikuti peluang, mengajukan diri, membentuk proyek/tim, dan berkomunikasi; administrator memperoleh ringkasan dan alat tata kelola data. | `apps/opportunities/views.py`; `apps/projects/views.py`; `apps/recommendations/views.py`; `apps/data_engineering/views.py` |
| Pengguna utama | Mahasiswa dan dosen, direpresentasikan oleh pilihan role `STUDENT` dan `LECTURER`. | `apps/accounts/models.py` |
| Pengguna administratif | Superuser mengakses manajemen pengguna, analitik, dan dashboard Data Engineering. | `apps/accounts/admin_views.py`; `apps/analytics/views.py`; `apps/data_engineering/views.py` |
| Batas sistem | Aplikasi web Django monolitik dengan HTML server-rendered; SQLite lokal atau PostgreSQL melalui `DATABASE_URL`; tidak ada frontend SPA terpisah yang terdeteksi. | `config/settings.py`; `config/urls.py`; `templates/`; `requirements.txt` |
| Fitur domain | Akun, profil dan skill, pencarian orang, peluang dan lamaran, proyek dan permintaan kolaborasi, komunitas, pesan, notifikasi, rekomendasi, analitik, dan pipeline data. | Aplikasi pada `apps/` dan route `config/urls.py` |

Tidak ditemukan bukti di source tentang hasil evaluasi manfaat terhadap pengguna, jumlah pengguna aktif, atau dampak akademik yang sudah terukur. Karena itu, manfaat di atas ditulis sebagai manfaat yang dituju oleh fungsi sistem.

## 2. Teknologi yang digunakan

| Teknologi | Fungsi dan penerapan | Bukti |
|---|---|---|
| Python 3.12 | Bahasa backend, algoritma Data Science, management command, dan konfigurasi aplikasi. Versi deployment dipatok pada `3.12.11`; README menyebut Python 3.12. | `render.yaml`; `README.md`; `data_science/` |
| Django 5.2.8 | Framework backend: URL routing, view, autentikasi, form, ORM, migrasi, admin, template, dan penyajian aplikasi. | `requirements.txt`; `config/settings.py`; `config/urls.py`; `apps/` |
| HTML/Django Template | Antarmuka dirender di server, memakai template dasar/partial dan context dari view. Tidak ditemukan framework frontend besar atau build Node. | `templates/base.html`; `templates/`; `config/settings.py` |
| CSS | Styling, sistem visual, layout responsif, dan media query. | `static/css/` |
| JavaScript native | Interaksi UI dan rendering chart. | `static/js/app.js`; `static/js/analytics.js`; `static/js/community-insights.js` |
| SQLite | Database default lokal, berkas `db.sqlite3`, dikelola melalui Django ORM dan migrasi. | `config/settings.py`; `README.md` |
| PostgreSQL + psycopg | Opsi database bila `DATABASE_URL` memakai skema `postgres` atau `postgresql`; konfigurasi mewajibkan SSL. | `config/settings.py`; `requirements.txt`; `render.yaml` |
| NumPy, Pandas, SciPy | Representasi, transformasi, agregasi data dan dukungan perhitungan numerik. Penggunaan terlihat pada analitik, skill gap, clustering, dan evaluasi. SciPy tercantum sebagai dependency; pemanggilan langsung tidak ditemukan pada modul inti yang ditinjau. | `requirements.txt`; `data_science/skill_gap.py`; `data_science/clustering.py`; `apps/analytics/services.py`; `apps/data_engineering/services.py` |
| scikit-learn | TF-IDF/cosine similarity, K-Means, StandardScaler, PCA, silhouette score, dan NDCG. | `requirements.txt`; `data_science/recommendation.py`; `data_science/clustering.py`; `data_science/evaluation.py` |
| Plotly | Grafik interaktif di dashboard; JavaScript vendor Plotly dilayani lewat view `plotly_bundle`. | `requirements.txt`; `apps/analytics/services.py`; `apps/analytics/views.py`; `static/js/analytics.js` |
| Pillow | Dukungan field gambar Django untuk avatar dan gambar posting. | `requirements.txt`; `apps/profiles/models.py`; `apps/community/models.py` |
| openpyxl | Pembuatan workbook ekspor; juga ada pada dependency. Import workbook demo menggunakan pembaca XLSX berbasis standard library menurut dokumentasi perintah. | `requirements.txt`; `apps/data_engineering/exports.py`; `apps/data_engineering/management/commands/seed_demo_data.py` |
| python-dotenv | Membaca `.env` lokal sebelum konfigurasi environment digunakan. | `requirements.txt`; `config/settings.py`; `.env.example` |
| Gunicorn | WSGI server pada perintah start deployment Render. | `requirements.txt`; `render.yaml` |
| WhiteNoise | Middleware dan storage static terkompresi untuk melayani aset statis. | `requirements.txt`; `config/settings.py`; `render.yaml` |
| django-cloudinary-storage / Cloudinary | Storage media pada konfigurasi non-debug; memerlukan tiga variable environment Cloudinary. | `requirements.txt`; `config/settings.py`; `render.yaml`; `.env.example` |
| Google Fonts / Material Symbols | Font dan ikon yang ditautkan dari layout dasar; bergantung pada layanan eksternal browser. | `templates/base.html` |

Tidak ada bukti penggunaan API OAuth, layanan email transaksional pihak ketiga, atau integrasi eksternal lain. Backend email default adalah console (`EMAIL_BACKEND`) bila tidak dioverride. `render.yaml` menyatakan konfigurasi target Render, tetapi tidak membuktikan aplikasi sudah dideploy atau layanan tersedia.

## 3. Struktur dan arsitektur sistem

### 3.1 Struktur direktori

| Direktori/berkas | Peran |
|---|---|
| `config/` | Settings, URL root, WSGI dan ASGI. |
| `apps/accounts/` | User, autentikasi, formulir pendaftaran/login, serta manajemen akun. |
| `apps/core/` | Beranda, ringkasan administrator, context navigasi. |
| `apps/profiles/` | Profil, pencarian orang, portofolio, pencapaian. |
| `apps/skills/` | Katalog skill dan skill pengguna. |
| `apps/opportunities/` | Peluang, persyaratan skill, lamaran. |
| `apps/interactions/` | Bookmark/simpan peluang. |
| `apps/projects/` | Proyek, anggota, kebutuhan skill, permintaan gabung, task. |
| `apps/community/` | Posting, komentar, reaksi dan seed aktivitas demo. |
| `apps/messaging/` | Percakapan langsung/grup dan pesan. |
| `apps/notifications/` | Notifikasi aktivitas domain. |
| `apps/recommendations/` | Event rekomendasi dan feedback. |
| `apps/analytics/` | Dashboard analitik dan rekam hasil algoritma. |
| `apps/data_engineering/` | Impor, pipeline kualitas, ekspor, seed data. |
| `data_science/` | Modul fungsi rekomendasi, skill gap, clustering, pencocokan tim, evaluasi. |
| `templates/` | Template HTML yang dikelompokkan per domain dan layout bersama. |
| `static/css/`, `static/js/` | Aset antarmuka. Tidak ditemukan file dalam `static/images/` pada inventaris saat audit. |
| `docs/` | Dokumentasi arsitektur, database, Data Science, Data Engineering, feature parity, progres, dan pengujian. |
| `manage.py`, `requirements.txt`, `render.yaml`, `.env.example` | Entrypoint Django, daftar dependency, deklarasi Render, contoh nama variable konfigurasi. |

### 3.2 Arsitektur dan hubungan komponen

Implementasi mengikuti pola monolit Django: request masuk ke URLconf, view memilih/memvalidasi data melalui form atau service, ORM berinteraksi dengan database, lalu view mengembalikan template atau berkas ekspor. Modul `data_science/` mengakses model domain Django dan mengembalikan hasil ke view/dashboard. Data Engineering memproses CSV dan menyimpan staging serta riwayat; tidak membentuk warehouse terpisah.

```mermaid
flowchart LR
    U[Mahasiswa / Dosen / Administrator] --> B[Browser: HTML CSS JavaScript]
    B --> M[Middleware Django]
    M --> R[URLconf: config/urls.py]
    R --> V[Views per domain]
    V --> F[Forms dan validasi]
    V --> S[Services aplikasi]
    S --> ORM[Django ORM]
    V --> DS[Modul data_science]
    DS --> ORM
    ORM --> DB[(SQLite lokal / PostgreSQL terkonfigurasi)]
    V --> T[Django Templates]
    T --> B
    V --> X[CSV / XLSX ekspor]
    S --> P[Plotly chart JSON]
    P --> B
    DE[CSV upload / command pipeline] --> S
```

### 3.3 Hubungan antaraplikasi utama

`accounts.User` merupakan entitas pusat dan menjadi foreign key pada profil, skill pengguna, konten, proyek, percakapan, notifikasi, lamaran, dan event. `skills.Skill` menghubungkan skill pengguna dengan persyaratan proyek/peluang. `opportunities` terhubung dengan `projects` melalui peluang pendanaan opsional. `recommendations` menyimpan referensi target sebagai tipe dan ID, bukan foreign key polimorfik langsung. `analytics.ModelRun` dan `data_engineering.PipelineRun` menyimpan histori proses yang terpisah.

### 3.4 Alur request-response

1. Browser meminta URL, kemudian middleware Django menjalankan sesi, autentikasi, CSRF, dan fungsi middleware lain sesuai `config/settings.py`.
2. `config/urls.py` meneruskan path ke URL aplikasi domain.
3. View memeriksa login/role/kepemilikan bila diterapkan, memproses form dan/atau memanggil service.
4. Django ORM membaca atau menulis model.
5. View mengirim context kepada Django Template atau membangun response CSV/XLSX; browser menampilkan halaman atau mengunduh hasil.

Rute utama terdapat di `config/urls.py`; definisi rute per domain terdapat pada `apps/*/urls.py`.

## 4. Analisis database

### 4.1 Engine dan konvensi skema

Database default adalah SQLite di `BASE_DIR / "db.sqlite3"`. Jika `DATABASE_URL` terisi, konfigurasi hanya menerima PostgreSQL dan menambahkan `sslmode=require`. Waktu menggunakan timezone `Asia/Jakarta` dengan `USE_TZ=True`. Primary key default adalah `BigAutoField`; pengecualian eksplisit dan relasi dijelaskan pada tabel. Model dan evolusi skema berada pada `apps/*/models.py` dan `apps/*/migrations/`.

### 4.2 Seluruh model, field, dan tipe

Kolom `id` bertipe `BigAutoField` dibuat otomatis kecuali tabel yang mewarisi abstraksi Django. Notasi `FK`, `O2O`, dan `M2M` menunjukkan relasi; tipe detail mengikuti field Django. Kolom nullable/opsional biasanya ditandai `null=True` dan/atau `blank=True` dalam source.

| Model (path) | Field dan tipe aktual | Fungsi/relasi |
|---|---|---|
| `accounts.User` (`apps/accounts/models.py`) | Field tambahan: `email (EmailField, unique)`, `role (CharField)`, `institution (CharField)`, `field_of_study (CharField)`, `is_demo (BooleanField)`. Mewarisi `AbstractUser` Django: username, password hash, nama, email dasar (di-override), status akun/staff/superuser, tanggal bergabung, dan field auth bawaan lain. | Akun dan identitas; role mahasiswa/dosen. |
| `profiles.Profile` (`apps/profiles/models.py`) | `user (O2O User)`, `bio (CharField)`, `interests (CharField)`, `location (CharField)`, `avatar (ImageField)`, `visibility (CharField)`, `is_available (BooleanField)`, `updated_at (DateTimeField)`. | Profil 1:1 pengguna, visibilitas dan ketersediaan kolaborasi. |
| `profiles.PortfolioItem` | `user (FK User)`, `title (CharField)`, `description (TextField)`, `role (CharField)`, `url (URLField)`, `start_date/end_date (DateField, nullable)`, `created_at (DateTimeField)`. | Item portofolio pengguna. |
| `profiles.Achievement` | `user (FK User)`, `title/issuer (CharField)`, `awarded_on (DateField, nullable)`, `proof_url (URLField)`. | Pencapaian/sertifikat pengguna. |
| `skills.Skill` (`apps/skills/models.py`) | `name (CharField, unique)`, `normalized_name (CharField, unique)`, `category (CharField)`, `created_at (DateTimeField)`. | Taksonomi skill kanonis. Nama normalisasi dihitung ketika `save()`. |
| `skills.UserSkill` | `user (FK User)`, `skill (FK Skill)`, `proficiency (CharField)`, `evidence_url (URLField)`, `created_at (DateTimeField)`. Unik per user-skill. | Relasi M:N pengguna-skill dengan tingkat kemahiran. |
| `opportunities.Opportunity` (`apps/opportunities/models.py`) | `owner (FK User, nullable)`, `title (CharField)`, `slug (SlugField, unique)`, `category (CharField)`, `organization/location/summary (CharField)`, `description (TextField)`, `eligibility (CharField)`, `benefits (TextField)`, `funding_amount (CharField)`, `skills (M2M Skill melalui OpportunitySkillRequirement)`, `deadline/checked_at (DateField)`, `source_name (CharField)`, `source_url (URLField)`, `status (CharField)`, `created_at/updated_at (DateTimeField)`. | Peluang kompetisi, beasiswa, magang, riset, pendanaan dan kategori lain. |
| `opportunities.OpportunitySkillRequirement` | `opportunity (FK Opportunity)`, `skill (FK Skill)`, `is_required (BooleanField)`, `minimum_proficiency (CharField)`. Unik opportunity-skill. | Persyaratan skill peluang. |
| `opportunities.OpportunityApplication` | `opportunity (FK Opportunity)`, `applicant (FK User)`, `message (CharField)`, `status (CharField)`, `created_at/updated_at (DateTimeField)`. Unik opportunity-applicant. | Lamaran dan status prosesnya. |
| `interactions.SavedOpportunity` (`apps/interactions/models.py`) | `user (FK User)`, `opportunity (FK Opportunity)`, `saved_at (DateTimeField)`. Unik user-opportunity. | Bookmark peluang. |
| `projects.Project` (`apps/projects/models.py`) | `owner (FK User)`, `title (CharField)`, `slug (SlugField, unique)`, `category (CharField)`, `description/team_needs (TextField)`, `status/visibility (CharField)`, `max_members (PositiveSmallIntegerField, nullable)`, `deadline (DateField, nullable)`, `funding_opportunity (FK Opportunity, nullable)`, `skills (M2M Skill melalui ProjectSkillRequirement)`, `created_at/updated_at (DateTimeField)`. | Workspace proyek; pemilik, status, visibilitas, kebutuhan anggota dan skill. |
| `projects.ProjectMember` | `project (FK Project)`, `user (FK User)`, `role (CharField)`, `joined_at (DateTimeField)`. Unik project-user. | Keanggotaan proyek. |
| `projects.ProjectSkillRequirement` | `project (FK Project)`, `skill (FK Skill)`, `is_required (BooleanField)`. Unik project-skill. | Skill yang dibutuhkan proyek. |
| `projects.CollaborationRequest` | `project (FK Project)`, `requester (FK User)`, `message (CharField)`, `status (CharField)`, `created_at/updated_at (DateTimeField)`. Unik project-requester. | Permintaan bergabung dan statusnya. |
| `projects.Task` | `project (FK Project)`, `title (CharField)`, `description (CharField)`, `assignee (FK User, nullable)`, `status (CharField)`, `due_date (DateField, nullable)`, `created_at/updated_at (DateTimeField)`. | Tugas sederhana per proyek. |
| `community.Post` (`apps/community/models.py`) | `author (FK User)`, `post_type (CharField)`, `content (CharField)`, `image (ImageField)`, `created_at/updated_at (DateTimeField)`. | Posting komunitas; jenis diskusi, karya, cari tim, riset, pembaruan proyek. |
| `community.Comment` | `post (FK Post)`, `author (FK User)`, `parent (FK self, nullable)`, `content (CharField)`, `created_at/updated_at (DateTimeField)`. | Komentar dan balasan bertingkat. |
| `community.Reaction` | `post (FK Post)`, `user (FK User)`, `kind (CharField)`, `created_at (DateTimeField)`. Unik post-user-kind. | Reaksi suka/dukungan pada post. |
| `messaging.Conversation` (`apps/messaging/models.py`) | `title (CharField)`, `is_group (BooleanField)`, `direct_key (CharField)`, `created_at/updated_at (DateTimeField)`. | Percakapan langsung/grup. `direct_key` unik bersyarat jika bukan string kosong. |
| `messaging.ConversationMember` | `conversation (FK Conversation)`, `user (FK User)`, `joined_at (DateTimeField)`, `last_read_at (DateTimeField, nullable)`. Unik conversation-user. | Keanggotaan/bacaan percakapan. |
| `messaging.Message` | `conversation (FK Conversation)`, `sender (FK User)`, `content (CharField)`, `created_at (DateTimeField)`. | Isi pesan. |
| `notifications.Notification` (`apps/notifications/models.py`) | `recipient (FK User)`, `actor (FK User, nullable)`, `kind (CharField)`, `message/url (CharField)`, `created_at (DateTimeField)`, `read_at (DateTimeField, nullable)`. | Notifikasi domain serta waktu baca. |
| `recommendations.RecommendationEvent` (`apps/recommendations/models.py`) | `user (FK User)`, `target_kind (CharField)`, `target_id (PositiveBigIntegerField)`, `target_label/target_url (CharField)`, `rank (PositiveSmallIntegerField)`, `score (FloatField)`, `reasons (JSONField)`, `feature_version (CharField)`, `outcome (CharField)`, `created_at (DateTimeField)`, `interacted_at (DateTimeField, nullable)`. | Rekam target, peringkat, skor dan interaksi rekomendasi. `target_id` bersifat polimorfik tanpa FK. |
| `recommendations.RecommendationFeedback` | `user (FK User)`, `target_kind (CharField)`, `target_id (PositiveBigIntegerField)`, `is_relevant (BooleanField)`, `comment (CharField)`, `created_at (DateTimeField)`. | Feedback relevansi eksplisit. |
| `analytics.ModelRun` (`apps/analytics/models.py`) | `algorithm/feature_version/status (CharField)`, `parameters/metrics/feature_summary (JSONField)`, `executed_by (FK User, nullable)`, `created_at (DateTimeField)`. | Metadata, hasil, parameter dan status run model. |
| `data_engineering.ImportBatch` (`apps/data_engineering/models.py`) | `owner (FK User, PROTECT)`, `source_filename (CharField)`, `target/status (CharField)`, `input_rows/accepted_rows/rejected_rows (PositiveIntegerField)`, `preview/staged_rows/errors (JSONField)`, `created_at (DateTimeField)`, `completed_at (DateTimeField, nullable)`. | Preview dan staging impor CSV; data staging dibersihkan saat konfirmasi berhasil. |
| `data_engineering.PipelineRun` | `name/status (CharField)`, `started_at/ended_at (DateTimeField)`, `input_rows/output_rows/rejected_rows (PositiveIntegerField)`, `error_message (CharField)`, `metrics (JSONField)`. | Status dan ringkasan eksekusi pipeline kualitas. |
| `data_engineering.DataQualityResult` | `run (FK PipelineRun)`, `dataset (CharField)`, `record_count (PositiveIntegerField)`, `score (FloatField)`, `metrics (JSONField)`, `created_at (DateTimeField)`. Unik run-dataset. | Metrik kualitas per dataset per eksekusi. |

Choice, default, batas panjang, indeks, dan constraint yang melengkapi tabel dapat dilihat di file `models.py` masing-masing. Migrasi awal dan migrasi tambahan tercantum di setiap direktori `apps/*/migrations/`.

### 4.3 ERD implementasi

```mermaid
erDiagram
    USER ||--|| PROFILE : memiliki
    USER ||--o{ PORTFOLIO_ITEM : menyusun
    USER ||--o{ ACHIEVEMENT : meraih
    USER ||--o{ USER_SKILL : mencantumkan
    SKILL ||--o{ USER_SKILL : dimiliki
    USER ||--o{ OPPORTUNITY : membuat
    OPPORTUNITY ||--o{ OPPORTUNITY_SKILL_REQUIREMENT : meminta
    SKILL ||--o{ OPPORTUNITY_SKILL_REQUIREMENT : disyaratkan
    USER ||--o{ OPPORTUNITY_APPLICATION : melamar
    OPPORTUNITY ||--o{ OPPORTUNITY_APPLICATION : menerima
    USER ||--o{ SAVED_OPPORTUNITY : menyimpan
    OPPORTUNITY ||--o{ SAVED_OPPORTUNITY : ditandai
    USER ||--o{ PROJECT : memiliki
    OPPORTUNITY o|--o{ PROJECT : mendanai
    PROJECT ||--o{ PROJECT_MEMBER : beranggotakan
    USER ||--o{ PROJECT_MEMBER : bergabung
    PROJECT ||--o{ PROJECT_SKILL_REQUIREMENT : membutuhkan
    SKILL ||--o{ PROJECT_SKILL_REQUIREMENT : disyaratkan
    PROJECT ||--o{ COLLABORATION_REQUEST : menerima
    USER ||--o{ COLLABORATION_REQUEST : meminta
    PROJECT ||--o{ TASK : memuat
    USER o|--o{ TASK : ditugaskan
    USER ||--o{ POST : menulis
    POST ||--o{ COMMENT : memiliki
    USER ||--o{ COMMENT : menulis
    COMMENT o|--o{ COMMENT : membalas
    POST ||--o{ REACTION : menerima
    USER ||--o{ REACTION : memberi
    CONVERSATION ||--o{ CONVERSATION_MEMBER : diikuti
    USER ||--o{ CONVERSATION_MEMBER : berpartisipasi
    CONVERSATION ||--o{ MESSAGE : berisi
    USER ||--o{ MESSAGE : mengirim
    USER ||--o{ NOTIFICATION : menerima
    USER o|--o{ NOTIFICATION : memicu
    USER ||--o{ RECOMMENDATION_EVENT : melihat
    USER ||--o{ RECOMMENDATION_FEEDBACK : memberi
    USER o|--o{ MODEL_RUN : menjalankan
    USER ||--o{ IMPORT_BATCH : mengunggah
    PIPELINE_RUN ||--o{ DATA_QUALITY_RESULT : menghasilkan
```

ERD menggambarkan relasi eksplisit model. Target rekomendasi tidak digambar sebagai relasi karena `target_kind` dan `target_id` bukan foreign key; target dapat berupa orang, proyek, atau peluang.

## 5. Analisis fitur dan alur implementasi

| Fitur | Tujuan dan alur penggunaan | Backend, model, dan antarmuka | Status |
|---|---|---|---|
| Registrasi, login, logout, reset password | Pengguna mendaftar sebagai mahasiswa/dosen; registrasi langsung membuat sesi. Login memakai username/password; logout POST. Password reset menggunakan view Django bawaan. | `apps/accounts/forms.py`, `apps/accounts/views.py`, `apps/accounts/urls.py`; `User`; halaman `templates/accounts/`. | Diimplementasikan. Email reset memakai backend console secara default; pengiriman email eksternal belum dikonfigurasi di source default. |
| Dashboard/beranda | Ringkasan statistik, peluang terbuka, proyek terbaru, skill populer; pengguna login juga menerima rekomendasi. Superuser mendapat ringkasan admin. | `apps/core/views.py`, `apps/core/admin_dashboard.py`, `templates/core/home.html`, `templates/core/home_dashboard.html`. | Diimplementasikan. |
| Profil dan pencarian orang | Pengguna mengubah bio/minat/lokasi/avatar dan skill, menambah portofolio/pencapaian; direktori mencari pengguna sesuai filter/visibilitas. | `apps/profiles/views.py`, `apps/profiles/forms.py`, `apps/skills/models.py`; template `profiles/detail.html`, `edit.html`, `item_form.html`, `private.html`, `people.html`. | Diimplementasikan. |
| Peluang akademik | Melihat dan menyaring peluang; pemilik membuat/mengubah; pengguna menyimpan, melamar, menarik lamaran; pemilik mengelola status pelamar. | `apps/opportunities/views.py`, `forms.py`, `models.py`, `apps/interactions/models.py`; template `opportunities/`. | Diimplementasikan. |
| Proyek dan tim | Membuat/menjelajah proyek, meminta bergabung, mengelola anggota, task, skill, dan status tim. | `apps/projects/views.py`, `forms.py`, `models.py`; template `projects/`. | Diimplementasikan. Model `Team` terpisah tidak ditemukan; tim direpresentasikan melalui proyek dan keanggotaan. |
| Komunitas | Feed, posting kategori, gambar, detail, komentar/balasan, reaksi, edit/hapus. | `apps/community/views.py`, `forms.py`, `models.py`; template `community/`; `static/js/community-insights.js`. | Diimplementasikan. |
| Pesan | Inbox dan percakapan langsung/grup; pesan berada pada conversation. | `apps/messaging/views.py`, `forms.py`, `models.py`; `templates/messaging/`. | Diimplementasikan. Tidak ditemukan WebSocket atau pembaruan real-time; pola implementasinya request web biasa. |
| Notifikasi | Melihat notifikasi, menandai satu/semua telah dibaca; jumlah unread disediakan pada context navigasi. | `apps/notifications/views.py`, `models.py`; `apps/core/context_processors.py`; `templates/notifications/list.html`. | Diimplementasikan. |
| Rekomendasi | Menampilkan kecocokan peluang/proyek/orang, filter kategori, pengurutan, halaman, serta input feedback relevansi. | `apps/recommendations/views.py`, `data_science/recommendation.py`, `models.py`; `templates/recommendations/list.html`. | Diimplementasikan. Rekomendasi peluang/proyek/orang tersedia; skor adalah ranking relatif dan bukan probabilitas sukses. |
| Data Science/Analytics | Dashboard ringkasan, skill supply-demand/gap, grafik kategori/aktivitas/proficiency/minat, clustering dan team matching. | `apps/analytics/`; `data_science/`; `templates/analytics/`. Akses dashboard dan clustering dibatasi superuser; team matching proyek punya pemeriksaan visibilitas/keanggotaan. | Diimplementasikan dengan kondisi data minimum untuk beberapa analisis. |
| Data Engineering | Unggah CSV skill/peluang, validasi dan preview, konfirmasi impor, pipeline kualitas, histori, dan ekspor CSV/XLSX. | `apps/data_engineering/forms.py`, `services.py`, `views.py`, `exports.py`, `management/commands/`; model `ImportBatch`, `PipelineRun`, `DataQualityResult`; template `data_engineering/`. | Diimplementasikan untuk target data yang disebutkan; bukan platform ETL terdistribusi/generik. |
| Administrasi | Pengelolaan akun dan model melalui halaman manajemen/admin Django; ringkasan statistik khusus superuser. | `apps/accounts/admin_views.py`, `apps/*/admin.py`, `templates/accounts/user_management*.html`, `templates/admin/base_site.html`. | Diimplementasikan. |
| Upload media | Avatar profil dan gambar posting memiliki field ImageField serta direktori upload. Storage lokal saat DEBUG dan Cloudinary saat non-debug. | `apps/profiles/models.py`, `apps/community/models.py`, `config/settings.py`, `.env.example`. | Diimplementasikan secara konfigurasi; keberhasilan penyimpanan di layanan Cloudinary live tidak diverifikasi. |
| Layanan/API publik | Endpoint JSON REST atau API eksternal. | Tidak terdeteksi pada `config/urls.py` atau `apps/*/urls.py`; antarmuka menggunakan rute Django HTML. | Belum tersedia berdasarkan source yang ditelusuri. |
| Chat real-time | Pesan langsung tersedia, tetapi transport real-time/socket tidak ditemukan. | `apps/messaging/`; tidak ada konfigurasi Channels/WebSocket dalam dependency/settings. | Parsial bila kebutuhan yang dimaksud chat real-time. |
| Pembayaran, konferensi video, OAuth, kalender eksternal | Tidak ditemukan model, route, dependency, atau konfigurasi terintegrasi pada source. | Pemeriksaan `requirements.txt`, `config/settings.py`, `config/urls.py`, `apps/`. | Belum tersedia berdasarkan source. |

## 6. Implementasi Data Science

### 6.1 Konsep dan sumber data

Fungsi Data Science menggunakan data operasional aplikasi melalui Django ORM: skill profil, teks bio/minat, persyaratan skill peluang/proyek, status proyek, profil yang terlihat, serta feedback rekomendasi. Angka tidak dikodekan sebagai hasil analisis statis; dashboard membentuk ringkasan dari record database. Seed demo diberi penanda sintetis (`is_demo` dan label konten) dan halaman menampilkan indikator keberadaan data demo (`apps/core/views.py`, `apps/analytics/services.py`).

### 6.2 Modul, algoritma, dan output

| Modul | Metode dan masukan | Output/penerapan | Bukti |
|---|---|---|---|
| Skill supply-demand dan gap | Jumlah profil pengguna per skill dibanding kebutuhan skill pada peluang terbuka dan proyek planning/active. Pandas membentuk tabel; NumPy menghitung `gap = max(0, demand - supply)` dan rasio. | Daftar skill tersedia, demand, gap, rasio; ringkasan skill umum/kekurangan dan chart. Indikator supply-demand, bukan peluang berhasil. | `data_science/skill_gap.py` |
| Rekomendasi peluang | Bio pengguna dibanding ringkasan/deskripsi dengan TF-IDF unigram/bigram dan cosine similarity. Kebutuhan skill wajib berbobot 1, opsional 0,5. Skor gabungan: 80% cakupan skill dan 20% kemiripan teks saat persyaratan ada; peluang tanpa skill memakai kemiripan teks bio. Peluang tertutup/kedaluwarsa dan yang sudah dilamar dikecualikan. | Ranking, skill cocok/kosong, alasan dan skor relatif. | `data_science/recommendation.py`; `apps/recommendations/views.py` |
| Rekomendasi orang | Skill komplementer/bersama dan kemiripan bio TF-IDF; filter profil tersedia dan public/member. Dalam implementasi, bobot sinergi skill 80%, kemiripan teks 20%. | Ranking kandidat rekan, skill komplementer dan alasan; profil privat/tidak tersedia dikecualikan. | `data_science/recommendation.py` |
| Rekomendasi proyek | Skill user dibanding kebutuhan skill proyek publik yang masih menerima anggota; proyek yang dimiliki/diikuti/permintaannya menunggu dikecualikan. | Ranking proyek dan kontribusi skill terhadap cakupan tim; memakai kepemilikan skill, tidak tingkat kemahiran atau similarity teks. | `data_science/recommendation.py`; `apps/recommendations/views.py` |
| Team matching | Algoritma greedy iteratif memilih kandidat yang menutup jumlah terbesar kebutuhan skill tim yang masih kosong; membatasi kapasitas, anggota/pemohon menunggu, profil visibel dan tersedia. | Kandidat, skill yang ditutup, gain cakupan, kebutuhan yang tersisa; tidak otomatis menambahkan anggota. | `data_science/team_matching.py`; `apps/analytics/views.py` |
| Clustering mahasiswa | Vektor biner kepemilikan skill, StandardScaler, K-Means dengan random state 42 dan n_init 10; jumlah cluster maksimum 3 dikurangi bila data tidak dapat membentuk partisi layak. Silhouette score dicatat; PCA 2D untuk scatter. | Kelompok skill dominan, jumlah anggota, metrik, titik scatter; status insufficient data dicatat tanpa cluster palsu. | `data_science/clustering.py`; `apps/analytics/models.py` |
| Evaluasi rekomendasi | Feedback relevansi eksplisit terbaru per user-target; minimal 10 feedback. Menghitung Precision@K, Recall@K, NDCG@K. | Status menunggu data jika ambang kurang; metrik offline jika sampel memadai. Klik/simpan/lamaran bukan ground truth dalam kode evaluasi. | `data_science/evaluation.py`; `apps/analytics/services.py` |
| Dashboard EDA | Hitungan ORM: pengguna/role, peluang, proyek, lamaran, posting/komentar/pesan; agregasi tanggal dan skill gap. Plotly membuat grafik; Pandas mengelompokkan aktivitas per bulan. | Kartu ringkasan, grafik pasokan-demand skill, kategori peluang, aktivitas bulanan, tingkat skill, minat dan clustering. | `apps/analytics/services.py`; `apps/core/admin_dashboard.py`; `templates/analytics/dashboard.html` |

### 6.3 Batas implementasi

Skor rekomendasi menunjukkan urutan relatif sesuai fitur yang dihitung, bukan probabilitas penerimaan atau keberhasilan. Kualitas hasil bergantung pada kelengkapan profil, skill, teks peluang/proyek, dan jumlah feedback. Clustering merupakan segmentasi eksploratif berbasis kepemilikan skill dan bukan label akademik. Fungsi analisis yang kekurangan data mengembalikan state ketersediaan; dashboard masih dapat menampilkan jumlah data yang tersedia. Tidak ditemukan rekomendasi proyek mandiri terpisah dari halaman rekomendasi/beranda; fungsi proyek dipakai dalam halaman rekomendasi saat ini.

## 7. Implementasi Data Engineering

### 7.1 Alur ingestion dan transformasi

1. Administrator memilih jenis target `skills` atau `opportunities` dan mengunggah CSV melalui `CSVImportForm`.
2. Parser memeriksa ukuran maks 5 MB, batas 5.000 baris, UTF-8, kolom wajib, duplikasi, kategori, format tanggal, deadline, dan URL HTTP/HTTPS; baris valid dipisahkan dari kesalahan.
3. Preview maksimal 10 baris dan daftar error (maksimal 100) disimpan di `ImportBatch`, bersama baris valid yang akan dikonfirmasi. Berkas mentah tidak disimpan sebagai file model.
4. Administrator melakukan konfirmasi melalui POST; transaksi membuat/update record domain. Setelah impor, staging dibersihkan dan batch berstatus completed. Kegagalan dicatat pada batch.
5. Quality pipeline membaca beberapa tabel melalui ORM, menghitung kelengkapan profil/peluang, keunikan skill, URL dan data kedaluwarsa, menyimpan `DataQualityResult` dan status/angka pipeline.
6. CSV/XLSX dapat diunduh; ekspor skill berisi agregat supply/demand. Tersedia pula ekspor kualitas dan workbook data pengguna khusus administrator.

| Komponen | Peran | Path bukti |
|---|---|---|
| Form dan validasi upload | Target CSV dan ekstensi/ukuran berkas. | `apps/data_engineering/forms.py` |
| Parser/ingestion | Baca, validasi, klasifikasi baris, preview dan staging. | `apps/data_engineering/services.py` |
| Konfirmasi | Otorisasi superuser, menjalankan impor, laporan status. | `apps/data_engineering/views.py` |
| Database metadata | Batch, stage/error, hasil kualitas dan histori. | `apps/data_engineering/models.py` |
| Quality pipeline | Memeriksa kualitas data domain melalui ORM dan Pandas. | `apps/data_engineering/services.py` |
| Ekspor | Agregat skill CSV dan workbook Excel. | `apps/data_engineering/exports.py`; `apps/data_engineering/views.py` |
| Command | Seed data demo dan menjalankan pipeline secara manual. | `apps/data_engineering/management/commands/`; `apps/community/management/commands/` |

### 7.2 Penyimpanan, integrasi, dan batasan

Data transaksi tetap berada pada tabel domain SQLite/PostgreSQL. Baris import tertahan sementara di JSONField batch hingga konfirmasi; tidak ada data warehouse atau orkestrator terdistribusi. Quality pipeline menyimpan metrik per run; bukan sistem profiling generik seluruh schema. CSV yang didukung berfokus pada taksonomi skill dan peluang. Workbook demo berasal dari `collab_hub_demo_seed_data.xlsx` dan perintahnya berada di `apps/data_engineering/management/commands/seed_demo_data.py`; README menjelaskan label dan pemetaan data simulasi.

Data Engineering menyediakan ingestion dan pengamatan kualitas atas sumber transaksi yang kemudian dibaca oleh Data Science. Secara alur, Data Engineering dapat menambahkan/menjaga data skill dan peluang, sedangkan Data Science mengolah record domain untuk analitik, rekomendasi, dan pencocokan. Kedua komponen memakai database aplikasi yang sama, tetapi pipeline kualitas dan model algoritmik memiliki model histori terpisah.

## 8. Implementasi antarmuka

### 8.1 Layout, navigasi, dan komponen

`templates/base.html` menyediakan layout bersama, navigasi desktop/mobile, branding, stylesheet global, notifikasi/pesan flash, dan area konten. Pengguna terautentikasi mendapatkan sidebar dan navigasi bawah; pengguna anonim menggunakan halaman publik. Template memakai `templates/components/form_fields.html` untuk elemen formulir tertentu. CSS mencakup desain soft-brutalist, token warna cobalt/ivory/charcoal, kartu, toolbar pencarian, dan breakpoint. Bukti media query tampak antara lain pada `static/css/soft-brutalist.css`, `static/css/polish.css`, `static/css/recommendations-redesign.css`, dan `static/css/redesign-polish.css`. Beberapa stylesheet menghormati `prefers-reduced-motion`.

### 8.2 Inventaris halaman

| Area | Halaman/template dan kegunaan | Bukti rute/view |
|---|---|---|
| Umum | `core/landing.html` halaman publik; `core/home.html` beranda; `core/home_dashboard.html` bagian dashboard. | `config/urls.py`; `apps/core/views.py` |
| Akun | `accounts/register.html`, `login.html`, enam template reset password/email/subject; tiga halaman user management. | `apps/accounts/urls.py`; `apps/accounts/views.py`; `apps/accounts/admin_views.py` |
| Profil/orang | `profiles/detail.html`, `private.html`, `edit.html`, `item_form.html`, `people.html`. | `apps/profiles/urls.py`; `apps/profiles/people_urls.py` |
| Peluang | `opportunities/list.html`, `detail.html`, `form.html`, `saved.html`, `applications.html`, `manage_applications.html`, `confirm_delete.html`. | `apps/opportunities/urls.py` |
| Proyek | `projects/list.html`, `detail.html`, `form.html`, `my_teams.html`, `requests.html`, `confirm_delete.html`. | `apps/projects/urls.py` |
| Komunitas | `community/feed.html`, `detail.html`, `post_form.html`. | `apps/community/urls.py` |
| Pesan | `messaging/inbox.html`, `detail.html`, `group_form.html`. | `apps/messaging/urls.py` |
| Notifikasi | `notifications/list.html`. | `apps/notifications/urls.py` |
| Rekomendasi | `recommendations/list.html`. | `apps/recommendations/urls.py` |
| Analytics | `analytics/dashboard.html`, `team_matching.html`. | `apps/analytics/urls.py` |
| Data Engineering | `data_engineering/dashboard.html`, `imports.html`. | `apps/data_engineering/urls.py` |
| Admin | `admin/base_site.html`. | `config/urls.py` |
| Reusable | `base.html`; `components/form_fields.html`. | `templates/` |

Inventaris source template lengkap terdapat pada direktori `templates/`; `password_reset_email.html` dan `password_reset_subject.txt` adalah template email, bukan halaman browser.

### 8.3 CSS dan JavaScript

CSS yang ditemukan: `admin-dashboard.css`, `admin-soft-brutalist.css`, `analytics.css`, `app.css`, `community-insights.css`, `domain.css`, `home-brutalist.css`, `home.css`, `landing.css`, `login.css`, `motion.css`, `polish.css`, `recommendations-redesign.css`, `recommendations.css`, `redesign-polish.css`, `register.css`, dan `soft-brutalist.css` pada `static/css/`. JavaScript: `analytics.js`, `app.js`, dan `community-insights.js` pada `static/js/`. Template dashboard memuat bundle Plotly dan script analitik. Aset gambar lokal tidak terdeteksi di `static/images/`; media pengguna ditangani melalui field upload.

Responsivitas diimplementasikan secara deklaratif melalui CSS media query dan navigasi mobile. Audit ini tidak menjalankan browser sehingga tidak menyatakan validasi visual lintas perangkat telah dilakukan.

## 9. Implementasi deployment

| Area | Yang tersedia di repository | Yang tidak dapat dipastikan dari repository |
|---|---|---|
| Platform | `render.yaml` mendeklarasikan service web Render, runtime Python, region Singapore, paket free. Nama deklarasi service adalah `collab-hub-v2`; ini nama konfigurasi lama, sedangkan nama resmi proyek dalam laporan ini tetap Collab Hub. | Apakah service pernah dibuat, URL publik, status, dan deployment aktual. |
| Build/start | Build menginstal `requirements.txt` dan menjalankan `collectstatic`; start menggunakan `gunicorn config.wsgi:application`. | Keberhasilan proses build atau startup di Render. |
| Environment | Nama variabel pada `.env.example`/`render.yaml`: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, `DATABASE_URL`, `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`; settings juga mengenali `VERCEL_URL`, `VERCEL_PROJECT_PRODUCTION_URL`, dan `EMAIL_BACKEND`. Nilai rahasia tidak ditampilkan. | Nilai aktual, konfigurasi dashboard Render, atau kredensial. |
| Database | SQLite lokal; PostgreSQL bila `DATABASE_URL` menggunakan skema yang didukung. Dependency psycopg tersedia. | Database production, backup, persistence, dan apakah migrasi pernah dijalankan di server. Build/start yang tercantum tidak menjalankan perintah `migrate`. |
| Media | File lokal saat debug; Cloudinary storage saat non-debug dan tiga variable Cloudinary diwajibkan. | Akun, bucket/cloud, dan berkas media production. |
| Static | `collectstatic`, `STATIC_ROOT=staticfiles`, WhiteNoise `CompressedManifestStaticFilesStorage`. | Hasil collect dan penyajian aset live. |
| Keamanan transport/cookie | Setting production mengaktifkan SSL redirect, secure session/CSRF cookie, proxy SSL header dan HSTS satu jam; secret wajib jika `DEBUG=False`. | Nilai efektif di deployment dan pemeriksaan konfigurasi aktual. |

Dengan bukti yang tersedia, kesimpulan yang dapat dibuat adalah **deployment dikonfigurasi**, bukan **deployment terverifikasi telah dilakukan**. `README.md` mendokumentasikan cara menjalankan aplikasi lokal Windows.

## 10. Alur kerja pengguna keseluruhan

```mermaid
flowchart TD
    A[Pengunjung membuka Collab Hub] --> B{Sudah memiliki sesi?}
    B -- Tidak --> C[Beranda publik]
    C --> D[Registrasi atau login]
    D --> E[Profil dibuat / sesi aktif]
    B -- Ya --> F[Beranda pengguna]
    E --> G[Isi profil, minat, dan skill]
    F --> G
    G --> H{Pilih aktivitas}
    H --> I[Temukan orang dan rekan]
    H --> J[Jelajahi peluang]
    H --> K[Jelajahi/buat proyek]
    H --> L[Komunitas dan pesan]
    H --> M[Lihat rekomendasi]
    J --> N[Simpan atau ajukan lamaran]
    K --> O[Ajukan permintaan bergabung / kelola tim dan task]
    I --> P[Hubungi melalui pesan]
    N --> Q[Notifikasi dan status aplikasi]
    O --> Q
    L --> Q
    M --> R[Berikan feedback relevansi]
    S[Administrator] --> T[Manajemen pengguna]
    S --> U[Impor CSV dan konfirmasi]
    U --> V[Data domain tersimpan]
    S --> W[Jalankan quality pipeline / ekspor]
    V --> X[Analytics dan Data Science]
    G --> X
    N --> X
    O --> X
    R --> X
```

Diagram merangkum rute dan fungsi yang ditemukan; urutan tidak berarti setiap pengguna harus menuntaskan satu tahap sebelum tahap lain.

## 11. Status implementasi

Status berikut mengacu pada keberadaan implementasi kode, bukan hasil pengujian runtime atau pengukuran mutu produksi.

| Fitur | Status | Bukti dan ringkasan |
|---|---|---|
| Registrasi/login/logout | Implemented | `apps/accounts/views.py`, `forms.py`, `urls.py`; template akun. |
| Reset password | Implemented (alur bawaan Django) | `apps/accounts/urls.py`; template reset; default backend email console pada `config/settings.py`. |
| Beranda dan ringkasan admin | Implemented | `apps/core/views.py`, `admin_dashboard.py`; `templates/core/`. |
| Profil, visibility, avatar | Implemented | `apps/profiles/models.py`, `views.py`, `forms.py`; `templates/profiles/`. |
| Skill dan proficiency | Implemented | `apps/skills/models.py`; terintegrasi pada profil dan analitik. |
| Pencarian/rekomendasi orang | Implemented | `apps/profiles/views.py`; `data_science/recommendation.py`; `apps/recommendations/views.py`. |
| Peluang, detail, filter, bookmark | Implemented | `apps/opportunities/`; `apps/interactions/models.py`; template peluang. |
| Lamaran dan pengelolaan status | Implemented | `OpportunityApplication`, `apps/opportunities/views.py`. |
| Proyek, anggota, permintaan, task | Implemented | `apps/projects/models.py`, `views.py`; template proyek. |
| Model Team terpisah | Not Implemented | Tidak ada model Team; `docs/DATA_ENGINEERING.md` menjelaskan Teams workbook dipetakan menjadi Project. |
| Post, komentar bertingkat, reaksi | Implemented | `apps/community/models.py`, `views.py`; `templates/community/`. |
| Upload gambar komunitas/avatar | Implemented (integrasi storage bergantung konfigurasi) | `ImageField` pada `apps/community/models.py` dan `apps/profiles/models.py`; storage pada `config/settings.py`. |
| Percakapan langsung/grup | Implemented | `apps/messaging/models.py`, `views.py`, `urls.py`. |
| Chat real-time/WebSocket | Not Implemented | Tidak ditemukan konfigurasi Channels/WebSocket; pesan disediakan lewat view Django. |
| Notifikasi | Implemented | `apps/notifications/models.py`, `views.py`; context nav pada `apps/core/context_processors.py`. |
| Rekomendasi peluang/orang/proyek | Implemented | `data_science/recommendation.py`; konsumsi di `apps/recommendations/views.py`. |
| Skill gap dan supply-demand | Implemented | `data_science/skill_gap.py`; chart/export dalam `apps/analytics/`. |
| Clustering K-Means | Implemented (bersyarat kecukupan data) | `data_science/clustering.py`; `apps/analytics/views.py`; `ModelRun`. |
| Team matching | Implemented | `data_science/team_matching.py`; `apps/analytics/views.py`. |
| Evaluasi rekomendasi dari feedback | Implemented (bersyarat jumlah feedback) | `data_science/evaluation.py`; model RecommendationFeedback. |
| CSV ingestion skill/peluang | Implemented | `apps/data_engineering/forms.py`, `services.py`, `views.py`. |
| Pipeline kualitas dan histori | Implemented | `apps/data_engineering/services.py`, `models.py`; command `run_data_pipeline.py`. |
| Ekspor data | Implemented | CSV skill di `apps/data_engineering/views.py`; workbook di `apps/data_engineering/exports.py`; analitik skill di `apps/analytics/views.py`. |
| Import workbook demo sintetis | Implemented sebagai management command | `apps/data_engineering/management/commands/seed_demo_data.py`; workbook `collab_hub_demo_seed_data.xlsx`. |
| API REST publik | Not Implemented berdasarkan route yang ditemukan | URL root berisi rute halaman Django, bukan router API (`config/urls.py`). |
| Payment/OAuth/video meeting/integrasi kalender | Not Implemented berdasarkan dependency/config/source yang ditemukan | Tidak ditemukan model, route, atau konfigurasi terkait pada source repository. |
| Deployment Render | Partially Implemented: konfigurasi tersedia | `render.yaml`; tidak ada bukti deployment live. |
| Responsive layout | Implemented pada CSS | Media query pada stylesheet `static/css/`; tidak diverifikasi melalui browser pada audit ini. |

## 12. Kesimpulan dokumentasi

Repository berisi aplikasi web **Collab Hub** berbasis Python dan Django monolitik. Backend domain, autentikasi, ORM, template, dan admin berada dalam satu aplikasi; UI dibuat menggunakan Django Templates, CSS, dan JavaScript. SQLite menjadi konfigurasi lokal standar, sedangkan PostgreSQL, WhiteNoise, Gunicorn, serta Cloudinary memiliki konfigurasi yang mengarah pada penggunaan deployment.

Fitur kolaborasi yang terwujud mencakup akun dan profil, pencarian orang, peluang dan lamaran, bookmark, proyek/tim berbasis keanggotaan proyek, komunitas, pesan, notifikasi, dan rekomendasi. Kontribusi Data Science berupa analitik skill, ranking rekomendasi berbasis skill/teks, greedy team matching, clustering K-Means bersyarat, dan evaluasi berdasarkan feedback eksplisit. Kontribusi Data Engineering berupa impor CSV bertahap, pemeriksaan kualitas, histori pipeline, seed demo, dan ekspor.

Keterbatasan yang tampak dari implementasi adalah belum adanya model Team tersendiri, komunikasi real-time, API publik yang teridentifikasi, dan beberapa integrasi eksternal yang umum dijumpai pada platform kolaborasi (OAuth, pembayaran, kalender atau video). Sebagian analisis sengaja memerlukan profil/skill/feedback dalam jumlah memadai; skor kecocokan tidak mewakili peluang keberhasilan. Konfigurasi deployment belum membuktikan pelaksanaan deployment aktual.

Untuk pengembangan akademik selanjutnya, dokumentasi dapat dilengkapi dengan hasil pengumpulan kebutuhan pengguna, diagram use case/sequence, evaluasi usability, validasi algoritma pada dataset berlabel, pengamatan sistem di lingkungan deployment, serta pembahasan batas data sintetis. Kegiatan tersebut berada di luar audit dokumentasi source ini dan tidak dinyatakan telah dilakukan.

### Referensi repository

- `README.md` dan `AGENTS.md` — deskripsi, setup lokal, dan konteks tujuan proyek.
- `docs/ARCHITECTURE.md`, `docs/DATABASE_DESIGN.md` — gambaran arsitektur dan skema terdokumentasi.
- `docs/DATA_SCIENCE.md`, `docs/DATA_ENGINEERING.md` — ringkasan konsep dan batas fitur terkait.
- `config/settings.py`, `config/urls.py`, `render.yaml`, `requirements.txt` — konfigurasi aplikasi/deployment/dependency.
- `apps/*/models.py`, `apps/*/views.py`, `apps/*/forms.py`, `apps/*/urls.py` — implementasi domain dan alur request.
- `data_science/*.py` — implementasi algoritma dan agregasi analitik.
- `templates/`, `static/css/`, `static/js/` — implementasi antarmuka.
