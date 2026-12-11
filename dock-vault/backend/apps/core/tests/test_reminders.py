"""Avisos: campana, página `/reminders/`, «Entendido» y aviso al entrar (paso 3.7)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.core import dates, reminders
from apps.core.storage import validate_upload
from apps.core.tests import files as f
from apps.documents import services
from apps.documents.models import Category
from apps.notes.models import Note
from conftest import post_json

pytestmark = pytest.mark.django_db


def note(owner, title="Nota", **fields):
    return Note.objects.create(owner=owner, title=title, **fields)


def doc(owner, name, days):
    uploaded = f.upload("a.pdf", f.pdf_bytes())
    return services.build_document(
        owner,
        uploaded,
        validate_upload(uploaded),
        name=name,
        category=Category.objects.get(owner=owner, code="identity"),
        tags=[],
        note="",
        expiration_date=dates.today() + timedelta(days=days),
    )


def in_days(days):
    return dates.today() + timedelta(days=days)


def page(client, headers):
    return client.get("/reminders/", **headers).json()


@pytest.fixture
def mixed(user):
    """Un caso de cada: recordatorio que ya llegó, futuro, visto, notas y documentos por fecha."""
    now = timezone.now()
    return {
        "due": note(user, "Llamar al banco", remind_at=now - timedelta(hours=1)),
        "seen": note(user, "Ya visto", remind_at=now - timedelta(hours=2), reminder_seen_at=now),
        "scheduled": note(user, "Futuro", remind_at=now + timedelta(days=3)),
        "expired_note": note(user, "Pagar luz", due_date=in_days(-1)),
        "soon_note": note(user, "Renovar seguro", due_date=in_days(10)),
        "far_note": note(user, "Lejana", due_date=in_days(90)),
        "expired_doc": doc(user, "Pasaporte", -5),
        "soon_doc": doc(user, "Licencia", 30),
        "far_doc": doc(user, "Cédula", 31),
    }


def test_pending_count_adds_due_reminders_and_expiring_notes_and_documents(user, mixed):
    # due + expired_note + soon_note + expired_doc + soon_doc (30 días aún cuenta; 31 no)
    assert reminders.pending_count(user) == 5


def test_page_groups_the_items_in_four_sections(auto_login_user, inertia_headers, mixed):
    data = page(auto_login_user, inertia_headers)
    assert data["component"] == "Reminders/Index"
    props = data["props"]
    titles = {key: [item["title"] for item in props[key]] for key in reminders.SECTIONS}
    assert titles == {
        "reminders": ["Llamar al banco"],
        "expired": ["Pasaporte", "Pagar luz"],  # por fecha: el más antiguo primero
        "soon": ["Renovar seguro", "Licencia"],
        "upcoming": ["Futuro"],
    }
    expired_doc = props["expired"][0]
    assert expired_doc["kind"] == "document" and expired_doc["url"].startswith("/documents/")
    assert props["reminders"][0]["url"] == f"/notes/?open={mixed['due'].pk}"
    assert props["reminders_count"] == 5


def test_shared_count_is_zero_for_visitors_and_counts_for_the_owner(
    client_for, auto_login_user, inertia_headers, mixed
):
    assert client_for().get("/login", **inertia_headers).json()["props"]["reminders_count"] == 0
    props = auto_login_user.get("/notes/", **inertia_headers).json()["props"]
    assert props["reminders_count"] == 5


def test_seen_marks_one_reminder_and_lowers_the_count(auto_login_user, user, mixed):
    response = auto_login_user.post(f"/reminders/notes/{mixed['due'].pk}/seen")
    assert response.status_code == 302 and response["Location"] == "/reminders/"
    mixed["due"].refresh_from_db()
    assert mixed["due"].reminder_seen_at is not None
    assert reminders.pending_count(user) == 4


def test_seen_all_marks_every_reminder_that_already_arrived(auto_login_user, user, mixed):
    other = note(user, "Otro", remind_at=timezone.now() - timedelta(minutes=5))
    auto_login_user.post("/reminders/seen")
    other.refresh_from_db()
    mixed["scheduled"].refresh_from_db()
    assert other.reminder_seen_at is not None
    assert mixed["scheduled"].reminder_seen_at is None  # el futuro no se toca
    assert reminders.pending_count(user) == 4


def test_another_users_notes_and_documents_never_show_up(
    create_user, client_for, inertia_headers, mixed
):
    stranger = create_user("otro@example.com")
    client = client_for(stranger)
    props = page(client, inertia_headers)["props"]
    assert all(props[key] == [] for key in reminders.SECTIONS)
    assert props["reminders_count"] == 0
    response = client.post(f"/reminders/notes/{mixed['due'].pk}/seen")
    assert response.status_code == 404
    mixed["due"].refresh_from_db()
    assert mixed["due"].reminder_seen_at is None


def test_pages_need_login_and_actions_need_post(client_for, auto_login_user, mixed):
    assert client_for().get("/reminders/").status_code == 302
    assert auto_login_user.get("/reminders/seen").status_code == 405


def test_login_flashes_the_pending_notices(client_for, user, test_password, inertia_headers, mixed):
    client = client_for()
    post_json(client, "/login", {"email": user.email, "password": test_password})
    flash = client.get("/documents/", **inertia_headers).json()["props"]["flash"]
    assert "5" in flash["success"]


def test_login_without_notices_flashes_nothing(client_for, user, test_password, inertia_headers):
    client = client_for()
    post_json(client, "/login", {"email": user.email, "password": test_password})
    assert not client.get("/documents/", **inertia_headers).json()["props"]["flash"]["success"]


def test_reminders_page_lists_at_most_the_upcoming_limit(auto_login_user, user, inertia_headers):
    later = timezone.now() + timedelta(days=1)
    for i in range(reminders.UPCOMING_LIMIT + 3):
        note(user, f"N{i}", remind_at=later + timedelta(minutes=i))
    upcoming = page(auto_login_user, inertia_headers)["props"]["upcoming"]
    assert len(upcoming) == reminders.UPCOMING_LIMIT
    assert upcoming[0]["title"] == "N0"  # el más próximo primero
