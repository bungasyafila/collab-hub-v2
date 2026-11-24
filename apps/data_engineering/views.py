import csv
from io import BytesIO

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render

from .exports import build_quality_workbook, build_user_data_workbook, skill_export_rows
from .forms import CSVImportForm
from .models import ImportBatch, PipelineRun
from .services import import_staged_rows, parse_csv_upload, run_quality_pipeline


def _superuser_only(request):
    return request.user.is_authenticated and request.user.is_superuser


@login_required
def dashboard(request):
    if not _superuser_only(request):
        return HttpResponseForbidden("Dashboard Data Engineering hanya tersedia bagi administrator.")
    latest_run = PipelineRun.objects.prefetch_related("quality_results").first()
    return render(request, "data_engineering/dashboard.html", {"latest_run": latest_run, "runs": PipelineRun.objects.all()[:10], "batches": ImportBatch.objects.select_related("owner")[:10]})


@login_required
def imports(request):
    if not _superuser_only(request):
        return HttpResponseForbidden("Impor data hanya tersedia bagi administrator.")
    form = CSVImportForm(request.POST or None, request.FILES or None)
    batch = None
    if request.method == "POST" and form.is_valid():
        try:
            result = parse_csv_upload(form.cleaned_data["csv_file"], form.cleaned_data["target"])
            batch = ImportBatch.objects.create(
                owner=request.user,
                source_filename=form.cleaned_data["csv_file"].name[:255],
                target=form.cleaned_data["target"],
                input_rows=result["input_rows"],
                accepted_rows=len(result["accepted"]),
                rejected_rows=len(result["errors"]),
                preview=result["accepted"][:10],
                staged_rows=result["accepted"],
                errors=result["errors"][:100],
            )
        except (ValueError, csv.Error) as error:
            form.add_error("csv_file", str(error))
    return render(request, "data_engineering/imports.html", {"form": form, "batch": batch, "batches": ImportBatch.objects.all()[:25]})


@login_required
def confirm_import(request, batch_id):
    if not _superuser_only(request):
        return HttpResponseForbidden("Impor data hanya tersedia bagi administrator.")
    batch = get_object_or_404(ImportBatch, pk=batch_id, status=ImportBatch.Status.PREVIEW)
    if request.method != "POST":
        return redirect("data-imports")
    try:
        count = import_staged_rows(batch)
        messages.success(request, f"{count} baris berhasil diimpor.")
    except Exception as error:
        batch.refresh_from_db()
        batch.status = ImportBatch.Status.FAILED
        batch.staged_rows = []
        batch.errors = [*batch.errors, {"error": f"{type(error).__name__}: {error}"}][:100]
        batch.save(update_fields=["status", "staged_rows", "errors"])
        messages.error(request, "Impor gagal; periksa laporan batch.")
    return redirect("data-imports")


@login_required
def run_pipeline(request):
    if not _superuser_only(request):
        return HttpResponseForbidden("Pipeline hanya dapat dijalankan administrator.")
    if request.method == "POST":
        run = run_quality_pipeline()
        if run.status == PipelineRun.Status.SUCCEEDED:
            messages.success(request, "Pipeline kualitas data berhasil dijalankan.")
        else:
            messages.error(request, f"Pipeline gagal: {run.error_message}")
    return redirect("data-engineering-dashboard")


@login_required
def export_skills(request):
    if not _superuser_only(request):
        return HttpResponseForbidden("Ekspor data hanya tersedia bagi administrator.")
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="collabhub-skill-analytics.csv"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(["skill", "profile_supply", "opportunity_demand", "project_demand", "total_demand"])
    writer.writerows(skill_export_rows())
    return response


@login_required
def export_quality_excel(request):
    if not _superuser_only(request):
        return HttpResponseForbidden("Ekspor data hanya tersedia bagi administrator.")
    output = BytesIO()
    build_quality_workbook().save(output)
    response = HttpResponse(
        output.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = 'attachment; filename="collabhub-kualitas-data.xlsx"'
    return response


@login_required
def export_user_data_excel(request):
    if not _superuser_only(request):
        return HttpResponseForbidden("Ekspor data pengguna hanya tersedia bagi administrator.")
    output = BytesIO()
    build_user_data_workbook().save(output)
    response = HttpResponse(
        output.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = 'attachment; filename="collabhub-data-pengguna.xlsx"'
    return response
