from django.db import migrations, models
from django.db.models import Q


class Migration(migrations.Migration):
    """Paso 1 de «categorías por usuario»: el candado y el código único POR PERSONA (antes era global)."""

    dependencies = [("documents", "0004_seed_default_categories")]

    operations = [
        migrations.AddField(
            model_name="category", name="is_locked", field=models.BooleanField(default=False)
        ),
        migrations.RemoveConstraint(model_name="category", name="uniq_category_code"),
        migrations.AddConstraint(
            model_name="category",
            constraint=models.UniqueConstraint(
                fields=("owner", "code"),
                condition=Q(code__isnull=False),
                name="uniq_category_code_per_owner",
            ),
        ),
    ]
