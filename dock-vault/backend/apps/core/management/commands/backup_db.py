import tempfile
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.core import backup
from apps.core.logs import human_size, log_error, log_ok


class Command(BaseCommand):
    help = (
        "Copia de seguridad de la base de datos (pg_dump) al bucket de respaldo de R2 (o a backups/ si no hay "
        "bucket) y borra las más viejas que BACKUP_RETENTION_DAYS. --files copia también los archivos. "
        "En producción: cron diario."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--files",
            action="store_true",
            help="Copia también los archivos de R2 al bucket de respaldo.",
        )
        parser.add_argument("--list", action="store_true", help="Solo muestra las copias que hay.")

    def handle(self, *args, **options):
        try:
            if options["list"]:
                return self.show()
            with tempfile.TemporaryDirectory() as tmp:
                dump = backup.dump_database(Path(tmp) / "docvault.dump")
                size = dump.stat().st_size
                key = backup.backup_key()
                where = backup.store(dump, key)
            removed = backup.prune()
            log_ok(
                "backup",
                "db",
                None,
                "copia de la base de datos hecha",
                where=where,
                size=human_size(size),
                pruned=removed,
            )
            self.stdout.write(
                f"Copia hecha: {where} ({human_size(size)}) · borradas por antiguas: {removed}"
            )
            if options["files"]:
                copied, skipped = backup.sync_files()
                self.stdout.write(f"Archivos: {copied} copiados · {skipped} ya estaban")
        except backup.BackupError as error:
            log_error("backup", "db", None, "la copia falló", cause=str(error)[:200])
            raise CommandError(str(error)) from error

    def show(self):
        rows = backup.list_backups()
        where = (
            f"bucket {settings.BACKUP_BUCKET_NAME}"
            if backup.uses_bucket()
            else str(settings.BACKUP_DIR)
        )
        self.stdout.write(
            f"{len(rows)} copias en {where} (retención: {settings.BACKUP_RETENTION_DAYS} días)"
        )
        for key, when, size in rows:
            self.stdout.write(f"  {key}  {when:%Y-%m-%d %H:%M} UTC  {human_size(size)}")
