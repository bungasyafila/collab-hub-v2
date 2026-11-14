from django.core.management.base import BaseCommand

from apps.data_engineering.services import run_quality_pipeline


class Command(BaseCommand):
    help = "Jalankan pemeriksaan kualitas pada data aktual COLLAB HUB."

    def handle(self, *args, **options):
        run = run_quality_pipeline()
        if run.status == "failed":
            self.stderr.write(self.style.ERROR(f"Pipeline gagal: {run.error_message}"))
            return
        self.stdout.write(self.style.SUCCESS(f"Pipeline {run.pk} berhasil: {run.input_rows} input, {run.output_rows} dataset records."))
