# Rancangan presentasi Progress Project COLLAB HUB V2

Sumber utama: `docs/PROGRESS.md`, `docs/ARCHITECTURE.md`, `docs/DATA_ENGINEERING.md`, `docs/DATA_SCIENCE.md`, `docs/DATABASE_DESIGN.md`, `docs/FEATURE_PARITY.md`, kode Django, SQLite lokal dalam mode baca-saja, riwayat Git, dan template `Template Brone.pptx`.

| # | Judul | Pesan utama | Materi / visual | Bukti |
|---:|---|---|---|---|
| 1 | COLLAB HUB V2 | Platform menghubungkan keterampilan, peluang, dan kolaborasi akademik | Cover dengan identitas Brone | Brief dan template |
| 2 | Fondasi aplikasi dan data sudah terhubung | Fitur inti, data demo, dan analitik baseline sudah ada; kualitas evaluasi masih perlu diperkuat | Ringkasan tiga tahap | `docs/PROGRESS.md`, database |
| 3 | Masalah kolaborasi berawal dari data yang tersebar | Sulit mencari kompetensi dan peluang; V2 menghubungkan profil ke proyek | Tantangan → solusi | Brief; domain model |
| 4 | Nilai platform berbeda untuk tiap pengguna | Mahasiswa, dosen, dan administrator memakai informasi untuk keputusan yang berbeda | Tiga kelompok manfaat | Brief; role dan alur aplikasi |
| 5 | Kontribusi tim perlu disepakati sebelum diberi angka | Dua bidang punya tanggung jawab berbeda dan pekerjaan bersama | Kartu DE/DSA dan bar kontribusi kosong dengan rumus total 100% | Brief; nama DSA tersedia, nama DE/persentase tidak tersedia |
| 6 | Data mengalir dari sumber hingga keputusan pengguna | ORM dan SQLite menjadi jalur dari input ke pemrosesan dan penyajian | Diagram alur data dan peran DE/DSA | `docs/ARCHITECTURE.md`, `docs/DATA_ENGINEERING.md` |
| 7 | Analitik mengikuti tahapan yang dapat ditinjau | Pemahaman bisnis, data, persiapan, analitik, evaluasi, dan delivery punya keluaran yang jelas | Enam tahap dengan keluaran | `docs/DATA_SCIENCE.md`, kode |
| 8 | Database memuat data demo, sementara kebutuhan skill masih tipis | Profil dan katalog skill cukup terisi; label kebutuhan proyek/peluang masih sedikit | Kartu hitungan dan contoh skill anonim | Snapshot SQLite baca-saja, 24 Nov 2026 |
| 9 | Sistem memakai baseline yang dapat dijelaskan | Ranking, skill gap, team matching, dan clustering punya metode serta batas masing-masing | Empat metode + catatan evaluasi | `data_science/*.py`, `apps/recommendations/views.py`, `analytics.ModelRun` |
| 10 | Fitur inti mencakup discovery hingga administrasi | Modul aplikasi tersedia lintas akun, kolaborasi, analitik, komunikasi, dan admin | Matriks fitur/status | Views, URLs, models, templates, tests |
| 11 | Django menyatukan UI, transaksi, dan analitik | Template melayani antarmuka; service analitik membaca SQLite dan mengembalikan hasil | Diagram arsitektur editable | `docs/ARCHITECTURE.md`, `config/urls.py`, apps |
| 12 | Stack sesuai implementasi di repository | Django monolith memakai SQLite, template HTML, aset native, dan pustaka analitik Python | Tabel per lapisan | `requirements.txt`, README, settings |
| 13 | Riwayat Git menunjukkan empat checkpoint utama | Pengembangan tercatat dari fondasi sampai integrasi data demo dan UI | Timeline empat tanggal dan hash | `git log` lokal |
| 14 | Bidang kerja DE dan DSA saling melengkapi | DE menyiapkan penyimpanan/alur data; DSA membangun analitik; integrasi menjadi kerja bersama | Dua kolom kerja dan area bersama | Kode dan dokumentasi; kepemilikan individual belum tercatat |
| 15 | Bukti tampilan perlu dilengkapi dengan screenshot aktual | Repository tidak menyediakan screenshot aplikasi yang dapat dipakai | Placeholder screenshot dengan route yang disarankan | Pemindaian aset workspace |
| 16 | Evaluasi masih dibatasi data kebutuhan dan feedback | Requirement skill masih jarang; feedback relevansi belum ada; clustering bersifat eksploratif | Tiga kendala dengan bukti | Snapshot SQLite dan `docs/PROGRESS.md` |
| 17 | Prioritas berikutnya adalah memperkuat bukti dan evaluasi | Perlu melengkapi requirement, mengumpulkan feedback, dan menyelesaikan review UI | Langkah lanjut tanpa tanggal | `docs/PROGRESS.md`, `docs/TESTING.md`, kode |
| 18 | Kolaborasi akademik dibangun oleh tim | Penutup mencantumkan proyek, peran, dan tempat foto kelompok asli | Placeholder foto dan nama anggota | Brief; nama DE belum tersedia |

## Input manual sebelum presentasi final

- Ganti `[Nama anggota DE]` dengan nama anggota DE yang benar.
- Isi persentase DE dan DSA berdasarkan kesepakatan/pembobotan kerja aktual; total harus 100%. Deck menggunakan rumus `DSA = 100% − DE` agar tidak mengarang angka.
- Masukkan foto kelompok asli pada slide 18.
- Ganti placeholder di slide 15 dengan screenshot terbaru dari aplikasi. Jangan gunakan gambar mockup sebagai bukti implementasi.
- Perbarui angka snapshot SQLite dan status lokal bila deck dipakai setelah 24 November 2026.
- Konfirmasi apakah rincian tugas personal di slide 14 sesuai pembagian kerja aktual; repository menunjukkan modul, bukan kepemilikan penulis.

## Catatan snapshot

- Statistik pada slide 8 berasal dari `db.sqlite3` yang dibuka dengan koneksi `mode=ro`; hitungan menyebut record demo secara eksplisit.
- Proyek dan peluang pada contoh ditampilkan sebagai data demo, bukan aktivitas pengguna nyata.
- Riwayat Git terbaru yang tercatat berakhir 22 November 2026. Working tree memiliki perubahan belum di-commit; tanggal 24 November adalah tanggal snapshot deck, bukan tanggal commit.
- Dokumen progres mencatat 53 tes lulus pada pemeriksaan terdahulu, tetapi tanggal pemeriksaan tidak dicantumkan. Deck tidak menyatakan pengujian baru dilakukan dalam pekerjaan presentasi ini.
