# Rancangan dan skema database

Database transaksi SQLite dikelola melalui Django ORM dan migrations. Waktu disimpan dengan timezone support (`Asia/Jakarta`). Model aktual dipisahkan ke domain apps.

## Relasi inti

- `accounts.User` adalah custom `AbstractUser`; `Profile` one-to-one; user memiliki `UserSkill` unik per skill, portfolio, achievement, aplikasi, bookmark, interaksi, dan keanggotaan proyek.
- `skills.Skill` adalah katalog dengan nama kanonis ternormalisasi. `Opportunity` terhubung melalui `OpportunitySkillRequirement`, pemilik opsional, dan `OpportunityApplication` unik per pelamar/peluang. Bookmark ada di `interactions.SavedOpportunity`.
- `Project` dimiliki user; `ProjectMember` unik per project/user; `ProjectSkillRequirement`, `Task`, dan `CollaborationRequest` terkait ke proyek.
- `community.Post` dimiliki user; `Comment` dapat memiliki parent untuk balasan; `Reaction` unik per post/user/jenis.
- `messaging.Conversation` menghubungkan peserta melalui model anggota; `Message` terkait percakapan dan pengirim. View membatasi akses ke anggota.
- `notifications.Notification` memiliki penerima dan aktor opsional serta metadata tujuan.
- `RecommendationEvent` dan `RecommendationFeedback` mencatat target/ranking/interaksi serta feedback eksplisit.
- `data_engineering.ImportBatch`, `PipelineRun`, dan `DataQualityResult` menyimpan riwayat staging/impor dan kualitas; `analytics.ModelRun` menyimpan algoritma, versi fitur, status, parameter, metrik, dan pelaksana.

Constraint unik, indeks status/waktu, serta foreign key didefinisikan pada model domain. Perubahan skema menggunakan migration. Tidak ada mart duplikat: agregasi dibaca ulang dari transaksi ORM karena skala SQLite lokal belum membenarkan warehouse terpisah.
