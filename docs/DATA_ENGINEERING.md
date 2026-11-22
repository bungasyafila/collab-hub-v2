# Data Engineering

Transactional profiles, skills, opportunities, applications, projects, community, and recommendation events in SQLite are the primary sources. `seed_demo_data` imports `collab_hub_demo_seed_data.xlsx` from the repository root. Every demo account has `is_demo=True`, a reserved `.invalid` email and unusable password; login rejects demo accounts. Profile/content labels identify synthetic attributes and avoid claiming real-person verification.

Run after migrations:

```powershell
python manage.py seed_demo_data
# Optional workbook path:
python manage.py seed_demo_data --workbook .\path\to\workbook.xlsx
```

The importer uses Python's standard library to read XLSX, checks required worksheets and columns before database writes, then imports atomically. It is idempotent using workbook IDs in deterministic slugs/content markers and upserts only its own marked records. Existing non-demo username/slug conflicts are skipped; row-level validation and unsupported mappings are printed. It does not provide a destructive cleanup switch because demo content may acquire real user interactions.

Mapping notes: Teams become Project workspaces because no Team model exists. Project progress and task priority are retained as descriptive text. The workbook's `created_demo` and `joined_demo` values are synthetic labels, not dates, so database timestamps use import time. Post tags and optional project references are retained in post text because Post has no tag or project relation. Supported opportunity categories map directly; other categories map to `OTHER`, and already-expired opportunities import as closed. Since no source URLs are supplied, opportunities use reserved `.invalid` URLs. AnalyticsSkills supplies profile skills and synthetic proficiency; it is not written as model output. The workbook does not define applications, bookmarks, or recommendation scores, so the command does not fabricate them. Names can correspond to real people; all other imported profile attributes are disclosed as synthetic and unverified.

## Ingestion and transformation

Admin-only CSV import supports skill and opportunity data. It checks encoding, file/row limits, required columns, types, categories, URLs, past deadlines, and duplicates. A preview and rejected-row report are shown before explicit confirmation. The raw upload is not retained; valid staged rows are kept in `ImportBatch` until confirmation, then cleared. Imports use a transaction and management history remains.

The reusable quality pipeline extracts through Django ORM, computes completeness, uniqueness, URL/deadline validity, and referential integrity indicators, then stores dataset results and run status, timing, row counts, and errors. Trigger it from the staff dashboard or with:

```powershell
python manage.py run_data_pipeline
```

CSV exports contain skill aggregates only, with no personal profile fields. SQLite analytical aggregates are computed from transactional ORM data instead of duplicated into a warehouse.

## Limitations

CSV ingestion currently targets skill taxonomy and opportunities. Quality checks cover selected high-value datasets and are not a complete generic schema profiler. Pipeline duration and row counts describe the current quality run; this is a local monitoring baseline, not a distributed orchestration system.
