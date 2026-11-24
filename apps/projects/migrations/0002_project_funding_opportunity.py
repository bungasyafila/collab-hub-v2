import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("opportunities", "0001_initial"),
        ("projects", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="project",
            name="team_needs",
            field=models.TextField(blank=True, help_text="Jelaskan peran, kontribusi, atau jumlah anggota tambahan yang diharapkan."),
        ),
        migrations.AddField(
            model_name="project",
            name="funding_opportunity",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="funded_projects",
                to="opportunities.opportunity",
                verbose_name="Peluang Akademik sumber pendanaan",
            ),
        ),
    ]
