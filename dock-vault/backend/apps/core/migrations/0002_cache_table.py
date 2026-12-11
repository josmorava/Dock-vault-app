"""Crea la tabla de la caché compartida (`django_cache`) al migrar, para no depender de un paso aparte."""

from django.core.management import call_command
from django.db import migrations


def create_cache_table(apps, schema_editor):
    call_command("createcachetable", database=schema_editor.connection.alias, verbosity=0)


class Migration(migrations.Migration):
    dependencies = [("core", "0001_unaccent")]
    operations = [migrations.RunPython(create_cache_table, migrations.RunPython.noop)]
