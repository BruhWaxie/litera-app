"""Seed the initial school subjects shown in the Register · Teacher Figma frame."""
from django.db import migrations

INITIAL_SUBJECTS = [
    ("Математика", "matematyka"),
    ("Українська мова", "ukrainska-mova"),
    ("Історія", "istoriia"),
    ("Англійська мова", "anhliiska-mova"),
    ("Біологія", "biolohiia"),
    ("Інформатика", "informatyka"),
]


def seed_subjects(apps, schema_editor):
    Subject = apps.get_model("accounts", "Subject")
    for name, slug in INITIAL_SUBJECTS:
        Subject.objects.get_or_create(slug=slug, defaults={"name": name})


def unseed_subjects(apps, schema_editor):
    Subject = apps.get_model("accounts", "Subject")
    slugs = [slug for _, slug in INITIAL_SUBJECTS]
    Subject.objects.filter(slug__in=slugs).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_subjects, reverse_code=unseed_subjects),
    ]
