from django.core.management.base import BaseCommand

from apps.core import trash
from apps.users import activity


class Command(BaseCommand):
    help = (
        "Elimina para siempre lo que lleva más de 30 días en la papelera (con sus archivos) y la actividad "
        "más vieja que ACTIVITY_RETENTION_DAYS. En producción: cron diario (spec 04)."
    )

    def handle(self, *args, **options):
        items = trash.purge_expired()
        entries = activity.purge_old()
        self.stdout.write(
            f"Papelera: {items} eliminados para siempre · actividad: {entries} entradas antiguas borradas"
        )
