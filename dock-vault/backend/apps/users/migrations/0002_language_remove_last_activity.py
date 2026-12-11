from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("users", "0001_initial")]

    operations = [
        migrations.AddField(
            model_name="user",
            name="language",
            field=models.CharField(
                choices=[("es", "Español"), ("en-us", "English")], default="es", max_length=10
            ),
        ),
        # La última actividad ahora vive en la sesión (ver apps/core/middleware.py)
        migrations.RemoveField(model_name="user", name="last_activity"),
        migrations.AlterField(
            model_name="user",
            name="dark_mode_preference",
            field=models.CharField(
                choices=[("system", "System"), ("light", "Light"), ("dark", "Dark")],
                default="system",
                max_length=10,
            ),
        ),
    ]
