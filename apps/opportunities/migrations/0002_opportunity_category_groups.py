from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [("opportunities", "0001_initial")]

    operations = [
        migrations.AddField(
            model_name="opportunity",
            name="benefits",
            field=models.TextField(blank=True, help_text="Benefit program atau dukungan yang disebutkan penyelenggara."),
        ),
        migrations.AddField(
            model_name="opportunity",
            name="funding_amount",
            field=models.CharField(blank=True, help_text="Nominal atau rentang pendanaan jika tercantum resmi.", max_length=120),
        ),
        migrations.AlterField(
            model_name="opportunity",
            name="category",
            field=models.CharField(
                choices=[
                    ("competition", "Kompetisi"),
                    ("scholarship", "Beasiswa"),
                    ("internship", "Magang"),
                    ("research", "Riset"),
                    ("funding", "Hibah & Pendanaan"),
                    ("research_program", "Program Penelitian"),
                    ("conference", "Konferensi"),
                    ("development", "Program Pengembangan"),
                    ("exchange", "Pertukaran"),
                    ("other", "Lainnya"),
                ],
                max_length=20,
            ),
        ),
    ]
