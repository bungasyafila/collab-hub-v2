# AGENTS.md — COLLAB HUB (Python/Django)

## 1. Konteks proyek

COLLAB HUB adalah platform kolaborasi mahasiswa dan dosen untuk menemukan rekan, proyek, kompetisi, kegiatan, dan peluang kolaborasi berdasarkan keterampilan, minat, serta pengalaman.

Repository ini adalah **pembangunan ulang** dari proyek COLLAB HUB sebelumnya yang menggunakan Next.js. Versi baru menggunakan:
- Python 3.12
- Django
- SQLite untuk database lokal
- HTML, CSS, dan JavaScript untuk antarmuka
- Pandas, NumPy, dan scikit-learn untuk pengolahan dan analisis data
- Plotly bila diperlukan untuk visualisasi

Tujuan utama:
1. Mempertahankan identitas visual dan alur fitur penting dari versi lama sejauh dapat diverifikasi dari source code atau screenshot.
2. Menggunakan Django sebagai backend utama (monolith). Jangan membuat backend Flask/FastAPI terpisah tanpa persetujuan.
3. Mengembangkan fitur Data Science yang benar-benar terhubung dengan data aplikasi.
4. Menghasilkan aplikasi yang dapat dijalankan dan diuji secara lokal di Windows.

## 2. Aturan repository dan keselamatan kerja

- Kerjakan hanya di repository/folder baru `collab-hub-python`.
- Repository Next.js lama `D:\Git\collab-hub` adalah **referensi baca-saja**. Jangan mengubah, menghapus, memindahkan, atau menimpa file di sana.
- Jangan menjalankan perintah Git yang menghapus atau menimpa pekerjaan, seperti `reset --hard`, `clean -fd`, atau force push.
- Jangan menghapus database, migration, file upload, atau data pengguna kecuali diminta secara eksplisit.
- Jangan menaruh secret, password, token, atau API key di source code. Gunakan environment variables dan sediakan `.env.example` bila dibutuhkan.
- Jangan mengklaim fitur sudah selesai sebelum implementasi dan pengujiannya benar-benar dilakukan.
- Sebelum menjalankan perintah yang berpotensi menghapus/mengubah banyak file, jelaskan dampaknya dan minta persetujuan.
- Jangan menyalin `node_modules`, `.next`, virtual environment, cache, atau database dari repository lama.

## 3. Cara bekerja

- Mulai dengan memeriksa struktur folder dan file yang sudah ada. Jangan mengasumsikan folder masih kosong.
- Baca dokumentasi dan kode yang relevan sebelum mengubahnya.
- Kerjakan secara bertahap, dalam perubahan kecil yang mudah ditinjau.
- Sebelum implementasi besar, sampaikan rencana singkat: file yang akan dibuat/diubah, tujuan, dan cara mengujinya.
- Jangan membangun seluruh aplikasi sekaligus. Prioritaskan fondasi yang dapat dijalankan, lalu tambahkan fitur satu per satu.
- Jika kebutuhan belum jelas atau ada keputusan arsitektur yang berdampak besar, tanyakan terlebih dahulu. Untuk detail kecil, pilih solusi sederhana dan konsisten.
- Setelah mengubah kode, jalankan pemeriksaan atau test yang relevan. Laporkan perintah yang dijalankan dan hasilnya secara jujur.
- Jika suatu perintah gagal, periksa penyebabnya dan jelaskan sebelum mencoba alternatif. Jangan mengulang perintah yang sama tanpa perubahan alasan atau pendekatan.
- Berikan instruksi terminal yang sesuai dengan Windows PowerShell jika pengguna perlu menjalankannya.

## 4. Arsitektur dan teknologi

- Gunakan Django sebagai aplikasi utama, termasuk routing, views, autentikasi, ORM, dan integrasi fitur Data Science.
- Gunakan SQLite selama pengembangan dan demo lokal. Jangan mengganti database ke PostgreSQL tanpa persetujuan.
- Gunakan Django Templates untuk merender HTML.
- Letakkan CSS, JavaScript, ikon, dan aset frontend di folder `static/`.
- Gunakan Django Forms atau ModelForms untuk validasi input bila sesuai.
- Gunakan Django ORM untuk akses database. Hindari raw SQL kecuali ada alasan teknis yang jelas.
- Pisahkan tanggung jawab ke Django apps berdasarkan domain fitur, bukan membuat satu file besar.
- Hindari dependency yang tidak diperlukan. Catat dependency proyek di `requirements.txt`.
- Jangan menambahkan framework frontend besar atau build tooling Node.js jika HTML, CSS, dan JavaScript biasa sudah cukup. npm/Node.js tidak diperlukan untuk fondasi Django ini.

Struktur awal yang disarankan (boleh disesuaikan berdasarkan kebutuhan nyata):

```text
collab-hub-python/
├── AGENTS.md
├── manage.py
├── requirements.txt
├── .env.example
├── config/
├── apps/
│   ├── accounts/
│   ├── profiles/
│   ├── opportunities/
│   ├── community/
│   ├── projects/
│   ├── interactions/
│   ├── recommendations/
│   └── analytics/
├── templates/
├── static/
│   ├── css/
│   ├── js/
│   └── images/
└── data_science/
```

Jangan membuat semua app dan file sekaligus jika belum dibutuhkan. Database `db.sqlite3` akan dibuat melalui proses migration Django, bukan dibuat manual.

## 5. Panduan antarmuka

- Pertahankan nama, tujuan, dan identitas COLLAB HUB.
- Sebelum membuat ulang halaman, periksa halaman, komponen, stylesheet, dan aset pada repository lama sebagai referensi baca-saja jika folder tersebut tersedia.
- Jangan menebak detail desain yang tidak terlihat. Jika referensi tidak cukup, gunakan desain konsisten dan sederhana, lalu tandai asumsi yang dibuat.
- Buat layout reusable melalui `base.html` dan template partial bila sesuai.
- Pastikan tampilan responsif untuk desktop dan layar yang lebih kecil.
- Gunakan semantic HTML, label form yang jelas, state kosong/loading/error yang informatif, dan kontras teks yang terbaca.
- Hindari menambahkan animasi atau elemen dekoratif yang mengganggu penggunaan.

## 6. Domain dan fitur utama

Fitur dikembangkan bertahap sesuai prioritas dan hasil pemeriksaan proyek lama:

1. **Accounts**: registrasi, login, logout, dan hak akses.
2. **Profiles**: profil mahasiswa/dosen, minat, keterampilan, tingkat kemampuan, pengalaman, portofolio, dan pencapaian.
3. **Opportunities**: kompetisi, proyek, penelitian, dan aktivitas; termasuk deskripsi, topik, keterampilan yang dibutuhkan, tingkat kemampuan, kapasitas tim, tenggat, dan status.
4. **Applications/interactions**: pencarian, melihat detail, menyimpan peluang, mengajukan lamaran, undangan, serta status penerimaan/penolakan.
5. **Projects/team**: proyek dan anggota tim.
6. **Community**: posting atau diskusi jika memang termasuk ruang lingkup versi yang dibangun.
7. **Recommendations**: rekomendasi peluang atau rekan kolaborasi.
8. **Analytics**: ringkasan dan visualisasi data yang relevan.

Jangan mengimplementasikan seluruh fitur di atas dalam satu tahap. Pastikan fondasi autentikasi, model data, dan alur utama berfungsi terlebih dahulu.

## 7. Panduan Data Science

Fitur Data Science harus memakai data yang berasal dari aktivitas aplikasi, seperti profil, keterampilan, peluang, lamaran, dan interaksi. Jangan mengarang hasil analisis seolah-olah berasal dari pengguna nyata.

Tahapan yang direncanakan:

- **Data preparation**: ambil data melalui Django ORM, bersihkan data, tangani nilai kosong/duplikat, dan siapkan fitur.
- **EDA dan skill analytics**: distribusi keterampilan, keterampilan yang banyak dimiliki, keterampilan yang banyak diminta, serta skill gap.
- **Content-based recommendation**: representasikan profil pengguna dan kebutuhan peluang sebagai fitur, lalu gunakan cosine similarity atau metode pembobotan yang dapat dijelaskan.
- **Clustering**: gunakan K-Means hanya jika jumlah dan kualitas data memadai. Lakukan scaling fitur yang sesuai dan evaluasi jumlah cluster; jangan memaksakan clustering pada data yang terlalu sedikit.
- **Team matching**: evaluasi kecocokan anggota berdasarkan kebutuhan dan cakupan keterampilan tim. Pertimbangkan keterampilan komplementer, bukan hanya kemiripan profil.
- **Evaluation**: pisahkan metrik offline dari feedback pengguna. Jangan menyebut skor kecocokan sebagai probabilitas keberhasilan.

Ketentuan:
- Dokumentasikan fitur yang digunakan, preprocessing, asumsi, parameter, dan keterbatasan.
- Hindari data leakage, khususnya saat mengevaluasi model rekomendasi.
- Jangan hardcode hasil rekomendasi atau angka dashboard sebagai hasil model.
- Untuk data demo, beri label yang jelas sebagai data dummy/simulasi.
- Jika data belum cukup, tampilkan status bahwa analisis belum tersedia atau gunakan data demonstrasi yang diberi label; jangan menampilkan kesimpulan statistik yang menyesatkan.
- Mulai dari baseline sederhana yang dapat dijelaskan sebelum mencoba model yang lebih kompleks.

## 8. Database dan kualitas data

- Gunakan model Django dengan nama dan relasi yang jelas.
- Tambahkan constraint, validasi, dan indeks jika memang dibutuhkan.
- Gunakan migration Django untuk setiap perubahan skema.
- Jangan mengedit migration lama yang sudah diterapkan kecuali ada alasan kuat dan sudah menjelaskan risikonya.
- Perhatikan relasi many-to-many seperti pengguna–keterampilan dan peluang–keterampilan yang dibutuhkan.
- Simpan waktu menggunakan dukungan timezone Django.
- Hindari menyimpan informasi yang sama berulang kali jika dapat diturunkan dengan aman.

## 9. Keamanan dan validasi

- Gunakan sistem autentikasi dan password hashing bawaan Django.
- Lindungi view yang memerlukan login dengan mekanisme Django.
- Validasi seluruh input dari pengguna di sisi server; validasi JavaScript hanya pelengkap.
- Gunakan proteksi CSRF bawaan Django pada form.
- Batasi akses agar pengguna hanya dapat mengubah data yang memang menjadi haknya.
- Jangan menampilkan secret atau informasi sensitif di log, template, atau pesan error.
- Jangan menonaktifkan fitur keamanan Django hanya untuk mengatasi error tanpa menjelaskan konsekuensinya.

## 10. Testing dan kriteria selesai

Untuk setiap fitur:
- Tambahkan test untuk logika penting, validasi, hak akses, dan alur utama.
- Jalankan `python manage.py check`.
- Jalankan test Django yang relevan, misalnya `python manage.py test`.
- Jika ada perubahan model, pastikan migration dibuat dan dapat diterapkan.
- Periksa halaman terkait secara manual jika memungkinkan.
- Laporkan hal yang belum diuji atau masih menjadi keterbatasan.

Sebuah fitur belum dianggap selesai hanya karena halaman berhasil dirender. Alur data, validasi, izin akses, dan kondisi error juga harus diperiksa.

## 11. Dokumentasi dan pelaporan perubahan

- Sediakan README yang menjelaskan tujuan proyek, setup Windows, aktivasi virtual environment, instalasi dependency, migration, pembuatan superuser, dan cara menjalankan server.
- Perbarui `requirements.txt` saat dependency berubah.
- Catat keputusan arsitektur penting dan asumsi.
- Setelah setiap tahap, ringkas:
  1. File yang dibuat/diubah.
  2. Fitur yang berhasil dibuat.
  3. Perintah pemeriksaan/test yang dijalankan.
  4. Hasil test.
  5. Langkah berikutnya dan hal yang belum selesai.

## 12. Instruksi khusus untuk Codex

Saat pertama kali membuka repository:
1. Baca `AGENTS.md` ini sampai selesai.
2. Periksa isi folder dan kondisi Git jika tersedia.
3. Jangan langsung mengimplementasikan seluruh aplikasi.
4. Ajukan rencana tahap pertama untuk fondasi Django yang minimal dan dapat dijalankan.
5. Tunggu persetujuan pengguna sebelum melakukan perubahan besar.

Saat pengguna meminta implementasi:
- Kerjakan hanya ruang lingkup yang diminta.
- Jangan melakukan refactor yang tidak relevan.
- Pertahankan perubahan pengguna yang sudah ada.
- Jangan mengubah repository lama.
- Jelaskan jika permintaan bertentangan dengan instruksi atau struktur yang sudah ada.
