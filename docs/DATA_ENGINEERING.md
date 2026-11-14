# Data Engineering

Transactional profiles, skills, opportunities, applications, projects, community, and recommendation events in SQLite are the primary sources. Synthetic `seed_demo_data` records have `is_demo=True` on users and explicit labels in sample content.

## Ingestion and transformation

Admin-only CSV import supports skill and opportunity data. It checks encoding, file/row limits, required columns, types, categories, URLs, past deadlines, and duplicates. A preview and rejected-row report are shown before explicit confirmation. The raw upload is not retained; valid staged rows are kept in `ImportBatch` until confirmation, then cleared. Imports use a transaction and management history remains.

The reusable quality pipeline extracts through Django ORM, computes completeness, uniqueness, URL/deadline validity, and referential integrity indicators, then stores dataset results and run status, timing, row counts, and errors. Trigger it from the staff dashboard or with:

```powershell
python manage.py run_data_pipeline
```

CSV exports contain skill aggregates only, with no personal profile fields. SQLite analytical aggregates are computed from transactional ORM data instead of duplicated into a warehouse.

## Limitations

CSV ingestion currently targets skill taxonomy and opportunities. Quality checks cover selected high-value datasets and are not a complete generic schema profiler. Pipeline duration and row counts describe the current quality run; this is a local monitoring baseline, not a distributed orchestration system.
