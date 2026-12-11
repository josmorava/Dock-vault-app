"""Envía los avisos push pendientes (spec 03 D12): recordatorios que llegaron y fechas que entran en «por vencer».

En producción lo lanza un cron cada 15 minutos; en desarrollo, `make reminders`.
"""

from django.core.management.base import BaseCommand

from apps.core import push


class Command(BaseCommand):
    help = "Send pending push notices (reminders and expiring notes and documents)."

    def handle(self, *args, **options):
        done = push.send_due_notices()
        self.stdout.write(f"send_reminders: {done} aviso(s) procesado(s)")
