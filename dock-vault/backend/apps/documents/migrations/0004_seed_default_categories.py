from django.db import migrations

# Copia fija de las categorías base de entonces: una migración no debe depender de código que luego cambia
BASE = [
    ("identity", "Identity", "#C7CCFF"),
    ("education", "Education", "#A8EDEA"),
    ("health", "Health", "#FFC2BF"),
    ("legal", "Legal", "#FFE0A3"),
    ("finance", "Finance", "#B5F0CD"),
    ("vehicles", "Vehicles", "#BBD9FF"),
    ("housing", "Housing", "#DCCBFF"),
    ("other", "Other", "#DADDE0"),
]


def seed(apps, schema_editor):
    category = apps.get_model("documents", "Category")
    for code, name, color in BASE:
        category.objects.update_or_create(
            code=code, defaults={"name": name, "color": color, "is_default": True, "owner": None}
        )


class Migration(migrations.Migration):
    """Crea las 8 categorías predefinidas (globales) al migrar. En 0006 pasan a ser una copia por usuario."""

    dependencies = [("documents", "0003_documents_v1")]

    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
