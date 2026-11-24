from django.core.management.base import BaseCommand
from django.db import transaction

from apps.skills.models import Skill


SKILL_GROUPS = {
    "Data Analytics & Statistics": [
        "Data Analysis", "Exploratory Data Analysis (EDA)", "Data Cleaning", "Data Wrangling",
        "Data Visualization", "Statistical Analysis", "Descriptive Statistics", "Inferential Statistics",
        "Probability", "Hypothesis Testing", "Regression Analysis", "A/B Testing",
        "Business Intelligence", "Dashboard Development", "Excel", "Power BI", "Tableau", "Looker Studio",
    ],
    "Programming & Databases": [
        "Python", "R", "SQL", "MySQL", "PostgreSQL", "SQLite", "MongoDB", "Git", "GitHub",
        "API Integration", "Data Structures and Algorithms",
    ],
    "Machine Learning & Artificial Intelligence": [
        "Machine Learning", "Supervised Learning", "Unsupervised Learning", "Deep Learning",
        "Natural Language Processing (NLP)", "Computer Vision", "Time Series Analysis", "Predictive Modeling",
        "Classification", "Regression", "Clustering", "Feature Engineering", "Model Evaluation",
        "Hyperparameter Tuning", "Recommendation Systems", "Generative AI", "Large Language Models (LLM)",
    ],
    "Data Engineering & Big Data": [
        "Data Engineering", "ETL", "ELT", "Data Pipeline", "Data Warehousing", "Data Modeling",
        "Apache Hadoop", "Apache Spark", "PySpark", "Apache Hive", "Apache Pig", "Apache Kafka",
        "Airflow", "Big Data Analytics", "Cloud Computing", "Data Integration", "Data Processing",
    ],
    "Deployment & MLOps": [
        "MLOps", "Model Deployment", "Flask", "Django", "FastAPI", "Streamlit", "Docker",
        "Model Monitoring", "CI/CD", "Cloud Deployment",
    ],
}


class Command(BaseCommand):
    help = "Tambah atau lengkapi taksonomi skill Data Science secara idempotent."

    @transaction.atomic
    def handle(self, *args, **options):
        created_count = 0
        updated_count = 0
        unchanged_count = 0
        for category, names in SKILL_GROUPS.items():
            for name in names:
                normalized = " ".join(name.casefold().split())
                skill = Skill.objects.filter(normalized_name=normalized).first()
                if skill is None:
                    Skill.objects.create(name=name, category=category)
                    created_count += 1
                elif skill.category != category:
                    skill.category = category
                    skill.save(update_fields=["category"])
                    updated_count += 1
                else:
                    unchanged_count += 1
        self.stdout.write(self.style.SUCCESS(
            f"Data Science skills: {created_count} ditambahkan, {updated_count} kategori dilengkapi, "
            f"{unchanged_count} sudah sesuai. Aman dijalankan berulang kali."
        ))
