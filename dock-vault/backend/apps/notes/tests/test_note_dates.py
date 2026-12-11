"""Vencimiento y recordatorio de las notas (paso 3.6)."""

from datetime import date, datetime, timedelta

import pytest
from django.utils import timezone

from apps.core import dates
from apps.notes.models import Note
from conftest import post_json

pytestmark = pytest.mark.django_db


def local(text):
    """«2026-12-10T09:00» en la hora de la app."""
    return timezone.make_aware(datetime.fromisoformat(text))


def future(days=2, hour="09:00"):
    return f"{(dates.today() + timedelta(days=days)).isoformat()}T{hour}"


def props_of(client, headers, query=""):
    return client.get(f"/notes/{query}", **headers).json()["props"]


def save(client, headers, note=None, **body):
    data = {"title": "Nota", "content": "", **body}
    if note is None:
        return post_json(client, "/notes/", data, **headers)
    return post_json(client, f"/notes/{note.id}/", data, method="put", **headers)


def test_create_with_due_date_and_reminder(auto_login_user, user, inertia_headers):
    when = future()
    save(auto_login_user, inertia_headers, due_date="2027-01-15", remind_at=when)
    note = Note.objects.get(owner=user)
    assert note.due_date == date(2027, 1, 15)
    assert note.remind_at == local(when)  # hora de la app (America/Panama), guardada con zona
    item = props_of(auto_login_user, inertia_headers)["notes"][0]
    assert item["due_date"] == "2027-01-15" and item["remind_at"] == when
    assert item["reminder_status"] == "scheduled"


def test_dates_are_optional_and_empty_means_none(auto_login_user, user, inertia_headers):
    save(auto_login_user, inertia_headers, due_date="", remind_at="")
    note = Note.objects.get(owner=user)
    assert note.due_date is None and note.remind_at is None


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"due_date": "15/01/2027"}, "note.due_date"),
        ({"remind_at": "mañana"}, "note.remind_at"),
        ({"remind_at": "2020-01-01T09:00"}, "note.remind_at"),  # en el pasado
    ],
)
def test_invalid_dates_are_rejected(auto_login_user, user, inertia_headers, caplog, body, field):
    save(auto_login_user, inertia_headers, **body)
    assert Note.objects.count() == 0
    assert field in props_of(auto_login_user, inertia_headers)["errors"]


def test_a_past_due_date_is_allowed(auto_login_user, user, inertia_headers):
    save(auto_login_user, inertia_headers, due_date="2020-01-01")
    item = props_of(auto_login_user, inertia_headers)["notes"][0]
    assert item["expiry_status"] == "expired"


def test_editing_other_fields_keeps_a_reminder_that_already_passed(
    auto_login_user, user, inertia_headers
):
    past = timezone.now() - timedelta(hours=1)
    note = Note.objects.create(owner=user, title="Vieja", remind_at=past)
    save(
        auto_login_user, inertia_headers, note,
        title="Vieja editada", remind_at=timezone.localtime(past).strftime("%Y-%m-%dT%H:%M"),
    )  # fmt: skip
    note.refresh_from_db()
    assert note.title == "Vieja editada"


def test_changing_dates_rearms_the_notices(auto_login_user, user, inertia_headers):
    now = timezone.now()
    note = Note.objects.create(
        owner=user, title="N", remind_at=now + timedelta(days=1), due_date=dates.today(),
        reminder_sent_at=now, reminder_seen_at=now, due_notified_at=now,
    )  # fmt: skip
    save(
        auto_login_user,
        inertia_headers,
        note,
        title="N",
        due_date="2027-03-01",
        remind_at=future(5),
    )
    note.refresh_from_db()
    assert note.reminder_sent_at is None and note.reminder_seen_at is None
    assert note.due_notified_at is None


def test_unchanged_dates_keep_the_notice_state(auto_login_user, user, inertia_headers):
    now = timezone.now()
    when = future(3)
    note = Note.objects.create(
        owner=user, title="N", remind_at=local(when), due_date=date(2027, 3, 1),
        reminder_sent_at=now, due_notified_at=now,
    )  # fmt: skip
    save(
        auto_login_user, inertia_headers, note, title="Otro", due_date="2027-03-01", remind_at=when
    )
    note.refresh_from_db()
    assert note.reminder_sent_at is not None and note.due_notified_at is not None


def test_reminder_status(user):
    now = timezone.now()
    due = Note.objects.create(owner=user, title="a", remind_at=now - timedelta(minutes=1))
    seen = Note.objects.create(
        owner=user, title="b", remind_at=now - timedelta(minutes=1), reminder_seen_at=now
    )
    later = Note.objects.create(owner=user, title="c", remind_at=now + timedelta(days=1))
    from apps.notes.views import reminder_status

    assert [reminder_status(n) for n in (due, seen, later)] == ["due", None, "scheduled"]


def test_sort_by_due_date_puts_notes_without_date_last(auto_login_user, user, inertia_headers):
    Note.objects.create(owner=user, title="Sin fecha")
    Note.objects.create(owner=user, title="Tarde", due_date=date(2027, 6, 1))
    Note.objects.create(owner=user, title="Pronto", due_date=date(2027, 1, 1))
    titles = [n["title"] for n in props_of(auto_login_user, inertia_headers, "?sort=due")["notes"]]
    assert titles == ["Pronto", "Tarde", "Sin fecha"]


def test_open_param_returns_that_note_only_if_it_is_mine(client_for, create_user, inertia_headers):
    ana, luis = create_user("ana@example.com"), create_user("luis@example.com")
    mine = Note.objects.create(owner=ana, title="Mía")
    theirs = Note.objects.create(owner=luis, title="Ajena")
    client = client_for(ana)
    assert props_of(client, inertia_headers, f"?open={mine.id}")["opened"]["title"] == "Mía"
    assert props_of(client, inertia_headers, f"?open={theirs.id}")["opened"] is None
    assert props_of(client, inertia_headers, "?open=no-es-uuid")["opened"] is None
