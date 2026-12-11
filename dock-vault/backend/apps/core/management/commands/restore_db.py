import tempfile

from django.core.management.base import BaseCommand, CommandError

from apps.core import backup
from apps.core.logs import log_error, log_ok


class Command(BaseCommand):
    help = (
        "Restaura la base de datos desde una copia: «latest», una clave del bucket (ver backup_db --list) o una "
        "ruta de archivo. BORRA los datos actuales: exige --yes."
    )

    def add_arguments(self, parser):
        parser.add_argument("source", nargs="?", default="latest")
        parser.add_argument(
            "--yes", action="store_true", help="Confirma que quieres reemplazar la base actual."
        )

    def handle(self, *args, **options):
        if not options["yes"]:
            raise CommandError(
                "Esto reemplaza TODOS los datos actuales. Repite el comando con --yes para confirmar."
            )
        try:
            with tempfile.TemporaryDirectory() as tmp:
                dump = backup.fetch(options["source"], tmp)
                backup.restore_database(dump)
        except backup.BackupError as error:
            log_error("backup", "restore", None, "la restauración falló", cause=str(error)[:200])
            raise CommandError(str(error)) from error
        log_ok("backup", "restore", None, "base de datos restaurada", source=options["source"])
        self.stdout.write(f"Base de datos restaurada desde {options['source']}.")
