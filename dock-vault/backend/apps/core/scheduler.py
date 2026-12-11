"""Planificador de tareas periódicas: un solo proceso de Python que lanza los comandos de mantenimiento a su hora.

Las tareas ya existen como comandos de `manage.py`; esto solo decide cuándo se ejecutan, sin cron del sistema ni
Celery. Se arranca con `python manage.py run_scheduler` y debe haber **una sola copia** en marcha (dos copias
enviarían los avisos dos veces). Si el proceso estuvo apagado, no recupera lo que se perdió: espera a la
siguiente hora.

Tareas:
- `send_reminders`: avisos push pendientes, cada 15 minutos.
- `send_expiry_emails`: correo con lo que vence o ya venció, cada día a las 08:00.
- `purge_trash`: vacía la papelera de más de 30 días y la actividad vieja, cada día a las 03:00.
- `backup_db --files`: copia de la base y de los archivos al bucket de respaldo, cada día a las 03:30
  (solo si hay `BACKUP_BUCKET_NAME`).
Las horas son las de `TIME_ZONE`.
"""

import io
import time as clock_time
from dataclasses import dataclass
from datetime import datetime, time, timedelta

from django.conf import settings
from django.core.management import call_command
from django.utils import timezone

from apps.core.logs import log_error, log_ok

MAX_SLEEP = 30  # segundos entre revisiones: así se nota enseguida si el reloj salta


@dataclass(frozen=True)
class Job:
    name: str
    command: str
    args: tuple = ()
    every: timedelta | None = None  # cada cuánto se repite…
    at: time | None = None  # …o la hora local de cada día

    def next_after(self, moment: datetime) -> datetime:
        """La próxima vez que toca, contando desde `moment`."""
        if self.every is not None:
            return moment + self.every
        local = timezone.localtime(moment)
        candidate = local.replace(hour=self.at.hour, minute=self.at.minute, second=0, microsecond=0)
        return candidate if candidate > local else candidate + timedelta(days=1)


def jobs() -> list[Job]:
    items = [
        Job("reminders", "send_reminders", every=timedelta(minutes=15)),
        Job("expiry_emails", "send_expiry_emails", at=time(8, 0)),
        Job("purge", "purge_trash", at=time(3, 0)),
    ]
    if settings.BACKUP_BUCKET_NAME:
        items.append(Job("backup", "backup_db", args=("--files",), at=time(3, 30)))
    return items


def run_job(job: Job) -> bool:
    """Ejecuta una tarea; si falla lo deja en el log y el planificador sigue con las demás."""
    try:
        call_command(job.command, *job.args, stdout=io.StringIO())
    except Exception:  # noqa: BLE001 - una tarea rota no debe parar a las otras
        log_error("scheduler", "job", None, "la tarea falló", tarea=job.name)
        return False
    log_ok("scheduler", "job", None, "tarea ejecutada", tarea=job.name)
    return True


def run_forever(now=timezone.now, sleep=clock_time.sleep, stop=lambda: False) -> None:
    schedule = {job: job.next_after(now()) for job in jobs()}
    log_ok(
        "scheduler",
        "start",
        None,
        "planificador en marcha",
        tareas=",".join(j.name for j in schedule),
    )
    while not stop():
        for job, due in list(schedule.items()):
            if due <= now():
                run_job(job)
                schedule[job] = job.next_after(now())
        wait = (min(schedule.values()) - now()).total_seconds()
        sleep(max(1.0, min(wait, MAX_SLEEP)))
