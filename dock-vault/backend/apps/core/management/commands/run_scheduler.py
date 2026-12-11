from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.core import scheduler


class Command(BaseCommand):
    help = (
        "Lanza a su hora los avisos push (cada 15 min), la limpieza de la papelera (03:00) y la copia de "
        "seguridad (03:30, si hay bucket de respaldo). Dejar UNA sola copia en marcha. --list solo muestra el plan."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--list", action="store_true", help="Muestra las tareas y su próxima ejecución."
        )

    def handle(self, *args, **options):
        if options["list"]:
            now = timezone.now()
            for job in scheduler.jobs():
                when = timezone.localtime(job.next_after(now)).strftime("%Y-%m-%d %H:%M")
                self.stdout.write(
                    f"{job.name:<10} {job.command} {' '.join(job.args)}".rstrip()
                    + f"  → próxima: {when}"
                )
            return
        try:
            scheduler.run_forever()
        except KeyboardInterrupt:
            self.stdout.write("Planificador detenido.")
