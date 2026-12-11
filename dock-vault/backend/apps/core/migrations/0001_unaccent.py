from django.contrib.postgres.operations import UnaccentExtension
from django.db import migrations


class Migration(migrations.Migration):
    """Activa la extensión `unaccent` de PostgreSQL: búsqueda insensible a acentos ("cedula" → "Cédula")."""

    dependencies = []

    operations = [UnaccentExtension()]
