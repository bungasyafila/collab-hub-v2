import csv
import io
from datetime import date
from urllib.parse import urlparse

import pandas as pd
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from apps.accounts.models import User
from apps.community.models import Post
from apps.interactions.models import SavedOpportunity
from apps.opportunities.models import Opportunity, OpportunityApplication
from apps.profiles.models import Profile
from apps.projects.models import Project
from apps.skills.models import Skill, UserSkill
from .models import DataQualityResult, PipelineRun

MAX_CSV_BYTES = 5 * 1024 * 1024
MAX_CSV_ROWS = 5000

REQUIRED_COLUMNS = {
    "skills": {"name"},
    "opportunities": {"title", "category", "organization", "summary", "description", "deadline", "source_name", "source_url"},
}

CATEGORY_ALIASES = {label.casefold(): value for value, label in Opportunity.Category.choices}


def parse_csv_upload(uploaded_file, target):
    if target not in REQUIRED_COLUMNS:
        raise ValueError("Jenis data impor tidak valid.")
    if uploaded_file.size > MAX_CSV_BYTES:
        raise ValueError("Ukuran CSV maksimal 5 MB.")
    try:
        content = uploaded_file.read().decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ValueError("File harus menggunakan encoding UTF-8.") from error
    reader = csv.DictReader(io.StringIO(content))
    columns = {str(name or "").strip().casefold() for name in (reader.fieldnames or [])}
    missing = sorted(REQUIRED_COLUMNS[target] - columns)
    if missing:
        raise ValueError(f"Kolom wajib belum tersedia: {', '.join(missing)}.")

    accepted, errors, seen = [], [], set()
    for row_number, raw_row in enumerate(reader, start=2):
        if row_number > MAX_CSV_ROWS + 1:
            errors.append({"row": row_number, "error": f"Batas maksimum adalah {MAX_CSV_ROWS} baris data."})
            break
        row = {str(key or "").strip().casefold(): (value or "").strip() for key, value in raw_row.items()}
        try:
            if target == "skills":
                name = " ".join(row.get("name", "").split())
                if not name:
                    raise ValueError("Nama skill wajib diisi.")
                key = name.casefold()
                if key in seen or Skill.objects.filter(normalized_name=key).exists():
                    raise ValueError("Skill duplikat.")
                seen.add(key)
                accepted.append({"name": name[:80], "category": row.get("category", "")[:80]})
            else:
                title = row.get("title", "")
                if not title or len(title) > 180:
                    raise ValueError("Judul wajib diisi dan maksimal 180 karakter.")
                category = row.get("category", "").casefold()
                category = category if category in Opportunity.Category.values else CATEGORY_ALIASES.get(category)
                if category not in Opportunity.Category.values:
                    raise ValueError("Kategori peluang tidak dikenali.")
                deadline = date.fromisoformat(row.get("deadline", ""))
                if deadline < timezone.localdate():
                    raise ValueError("Tenggat peluang sudah berlalu.")
                parsed_url = urlparse(row.get("source_url", ""))
                if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
                    raise ValueError("URL sumber harus menggunakan HTTP atau HTTPS.")
                key = title.casefold()
                if key in seen or Opportunity.objects.filter(title__iexact=title).exists():
                    raise ValueError("Peluang dengan judul tersebut sudah ada.")
                if not row.get("organization") or not row.get("summary") or not row.get("description") or not row.get("source_name"):
                    raise ValueError("Organisasi, ringkasan, deskripsi, dan nama sumber wajib diisi.")
                seen.add(key)
                accepted.append({"title": title, "category": category, "organization": row["organization"][:180], "location": row.get("location", "")[:160], "summary": row["summary"][:300], "description": row["description"], "eligibility": row.get("eligibility", "")[:400], "deadline": deadline.isoformat(), "source_name": row["source_name"][:180], "source_url": row["source_url"]})
        except (ValueError, TypeError) as error:
            errors.append({"row": row_number, "error": str(error)})
    return {"input_rows": len(accepted) + len(errors), "accepted": accepted, "errors": errors}


@transaction.atomic
def import_staged_rows(batch):
    if batch.status != batch.Status.PREVIEW or not batch.staged_rows:
        raise ValueError("Batch ini tidak memiliki baris yang siap diimpor.")
    rows = batch.staged_rows
    if batch.target == batch.Target.SKILLS:
        for row in rows:
            normalized = " ".join(row["name"].casefold().split())
            Skill.objects.get_or_create(normalized_name=normalized, defaults={"name": row["name"], "category": row.get("category", "")})
    elif batch.target == batch.Target.OPPORTUNITIES:
        for row in rows:
            base_slug = slugify(row["title"])[:180] or "opportunity"
            slug, suffix = base_slug, 2
            while Opportunity.objects.filter(slug=slug).exists():
                slug, suffix = f"{base_slug[:190]}-{suffix}", suffix + 1
            opportunity = Opportunity.objects.create(slug=slug, status=Opportunity.Status.OPEN, checked_at=timezone.localdate(), **row)
            opportunity.full_clean()
    else:
        raise ValueError("Target batch tidak didukung.")
    batch.status = batch.Status.COMPLETED
    batch.staged_rows = []
    batch.completed_at = timezone.now()
    batch.save(update_fields=["status", "staged_rows", "completed_at"])
    return len(rows)


def _rate(numerator, denominator):
    return round(100 * numerator / denominator, 2) if denominator else 0.0


def build_quality_results(run):
    users = User.objects.all()
    profiles = Profile.objects.select_related("user").all()
    opportunities = Opportunity.objects.all()
    skill_count = Skill.objects.count()
    user_skill_count = UserSkill.objects.count()
    projects = Project.objects.count()
    posts = Post.objects.count()
    applications = OpportunityApplication.objects.count()
    saved = SavedOpportunity.objects.count()

    profile_rows = list(profiles.values("bio", "interests", "user__institution", "user__field_of_study"))
    profile_df = pd.DataFrame(profile_rows, columns=["bio", "interests", "user__institution", "user__field_of_study"])
    profile_cells = profile_df.size
    profile_filled = int(profile_df.fillna("").astype(str).apply(lambda column: column.str.strip().ne("")).to_numpy().sum()) if profile_cells else 0
    profile_metrics = {"completeness_pct": _rate(profile_filled, profile_cells), "missing_cells": profile_cells - profile_filled, "fields_checked": int(profile_df.shape[1])}

    opportunity_rows = list(opportunities.values("title", "summary", "description", "organization", "source_url", "deadline"))
    opp_df = pd.DataFrame(opportunity_rows, columns=["title", "summary", "description", "organization", "source_url", "deadline"])
    opp_cells = opp_df.size
    opp_filled = int(opp_df.fillna("").astype(str).apply(lambda column: column.str.strip().ne("")).to_numpy().sum()) if opp_cells else 0
    expired_open = opportunities.filter(status=Opportunity.Status.OPEN, deadline__lt=timezone.localdate()).count()
    opp_metrics = {"completeness_pct": _rate(opp_filled, opp_cells), "missing_cells": opp_cells - opp_filled, "expired_open": expired_open, "source_url_valid_pct": _rate(opportunities.filter(source_url__startswith="http").count(), opportunities.count())}

    skill_names = list(Skill.objects.values_list("normalized_name", flat=True))
    skill_df = pd.DataFrame({"normalized_name": skill_names})
    unique_pct = _rate(skill_df["normalized_name"].nunique(), len(skill_df)) if len(skill_df) else 0
    fk_orphans = UserSkill.objects.filter(skill__isnull=True).count()
    skills_metrics = {"uniqueness_pct": unique_pct, "referential_orphans": fk_orphans, "empty_names": Skill.objects.filter(name="").count()}

    datasets = [
        ("profiles", profiles.count(), profile_metrics, profile_metrics["completeness_pct"]),
        ("opportunities", len(opportunity_rows), opp_metrics, round((_rate(opp_filled, opp_cells) + opp_metrics["source_url_valid_pct"] + (100 if expired_open == 0 else 0)) / 3, 2)),
        ("skills", skill_count, skills_metrics, round((unique_pct + (100 if fk_orphans == 0 else 0)) / 2, 2)),
    ]
    for dataset, count, metrics, score in datasets:
        DataQualityResult.objects.update_or_create(run=run, dataset=dataset, defaults={"record_count": count, "metrics": metrics, "score": score})
    return {
        "datasets": {dataset: {"record_count": count, "score": score, "metrics": metrics} for dataset, count, metrics, score in datasets},
        "totals": {"users": users.count(), "skills": skill_count, "user_skills": user_skill_count, "opportunities": opportunities.count(), "projects": projects, "posts": posts, "applications": applications, "saved_opportunities": saved},
    }


def run_quality_pipeline():
    run = PipelineRun.objects.create(name="Pemeriksaan kualitas data")
    try:
        run.input_rows = User.objects.count() + Skill.objects.count() + Opportunity.objects.count()
        run.metrics = build_quality_results(run)
        run.output_rows = sum(dataset["record_count"] for dataset in run.metrics["datasets"].values())
        run.status = PipelineRun.Status.SUCCEEDED
    except Exception as error:
        run.status = PipelineRun.Status.FAILED
        run.error_message = f"{type(error).__name__}: {error}"[:1000]
        run.rejected_rows = run.input_rows
    finally:
        run.ended_at = timezone.now()
        run.save(update_fields=["input_rows", "output_rows", "rejected_rows", "metrics", "status", "error_message", "ended_at"])
    return run
