import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    """Paso 3: la categoría ya siempre tiene dueño; se quita `is_default` y los documentos usan RESTRICT."""

    dependencies = [("documents", "0006_copy_categories_per_user")]

    operations = [
        migrations.RemoveField(model_name="category", name="is_default"),
        migrations.AlterField(
            model_name="category",
            name="owner",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="categories",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AlterField(
            model_name="document",
            name="category",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.RESTRICT,
                related_name="documents",
                to="documents.category",
            ),
        ),
    ]
