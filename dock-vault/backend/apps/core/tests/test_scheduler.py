"""Planificador de tareas: horas de ejecución, reparto de tareas y que una tarea rota no pare al resto."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from django.core.management import call_command

from apps.core import scheduler
from apps.core.scheduler import Job

PANAMA = ZoneInfo("America/Panama")


def at(hour, minute=0, day=10):
    return datetime(2026, 12, day, hour, minute, tzinfo=PANAMA)


def test_repeating_job_runs_again_after_its_interval():
    job = Job("reminders", "send_reminders", every=timedelta(minutes=15))
    assert job.next_after(at(10, 0)) == at(10, 15)


def test_daily_job_waits_for_todays_hour_or_tomorrows():
    job = Job("purge", "purge_trash", at=scheduler.time(3, 0))
    assert job.next_after(at(1, 0)) == at(3, 0)
    assert job.next_after(at(3, 0)) == at(
        3, 0, day=11
    )  # justo a la hora: ya tocó, la siguiente es mañana
    assert job.next_after(at(18, 30)) == at(3, 0, day=11)


def test_jobs_list_includes_backup_only_with_a_backup_bucket(settings):
    settings.BACKUP_BUCKET_NAME = ""
    assert [j.name for j in scheduler.jobs()] == ["reminders", "expiry_emails", "purge"]
    settings.BACKUP_BUCKET_NAME = "bucket"
    jobs = scheduler.jobs()
    assert [j.name for j in jobs] == ["reminders", "expiry_emails", "purge", "backup"]
    assert jobs[-1].args == ("--files",)


def test_run_forever_runs_each_job_when_due_and_survives_failures(monkeypatch, settings):
    settings.BACKUP_BUCKET_NAME = ""
    calls = []

    def fake_call(command, *args, **kwargs):
        calls.append(command)
        if command == "send_reminders":
            raise RuntimeError("push caído")

    monkeypatch.setattr(scheduler, "call_command", fake_call)
    clock = {"now": at(2, 50)}
    ticks = {"n": 0}

    def sleep(seconds):
        clock["now"] += timedelta(minutes=5)
        ticks["n"] += 1

    scheduler.run_forever(now=lambda: clock["now"], sleep=sleep, stop=lambda: ticks["n"] >= 7)
    # entre 02:50 y 03:25: dos vueltas de avisos (03:05 y 03:20, aunque fallen) y la limpieza de las 03:00, una sola vez
    assert calls.count("send_reminders") >= 2
    assert calls.count("purge_trash") == 1


def test_run_job_reports_success_and_failure(monkeypatch):
    monkeypatch.setattr(scheduler, "call_command", lambda *a, **k: None)
    assert scheduler.run_job(Job("x", "send_reminders")) is True

    def boom(*a, **k):
        raise RuntimeError("fallo")

    monkeypatch.setattr(scheduler, "call_command", boom)
    assert scheduler.run_job(Job("x", "send_reminders")) is False


@pytest.mark.django_db
def test_list_command_prints_every_job(capsys, settings):
    settings.BACKUP_BUCKET_NAME = "bucket"
    call_command("run_scheduler", "--list")
    out = capsys.readouterr().out
    assert "send_reminders" in out and "purge_trash" in out and "backup_db --files" in out
