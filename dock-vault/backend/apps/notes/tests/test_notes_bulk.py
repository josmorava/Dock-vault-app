"""Selección múltiple en Notas (spec 04): varias notas a la papelera de una vez, con «Deshacer»."""

import pytest

from apps.notes.models import Note
from apps.users.models import Activity
from conftest import post_json

pytestmark = pytest.mark.django_db


def flash(client, headers):
    return client.get("/notes/", **headers).json()["props"]["flash"]


def test_moves_selected_notes_to_the_trash_and_offers_undo(auto_login_user, user, inertia_headers):
    a = Note.objects.create(owner=user, title="A")
    b = Note.objects.create(owner=user, title="B")
    keep = Note.objects.create(owner=user, title="Sigue")
    response = post_json(auto_login_user, "/notes/bulk-trash", {"ids": [str(a.pk), str(b.pk)]})
    assert response.status_code == 302
    assert list(Note.objects.filter(owner=user)) == [keep]
    data = flash(auto_login_user, inertia_headers)
    assert data["success"] == "2 notas movidas a la papelera. Puedes restaurarlas durante 30 días."
    assert sorted(i["id"] for i in data["undo"]["items"]) == sorted([str(a.pk), str(b.pk)])
    assert {i["kind"] for i in data["undo"]["items"]} == {"note"}
    assert Activity.objects.filter(owner=user, action="note_trashed").count() == 2


def test_someone_elses_notes_are_ignored_and_nothing_selected_is_an_error(
    auto_login_user, create_user, user, inertia_headers
):
    other = Note.objects.create(owner=create_user("otra@example.com"), title="Ajena")
    post_json(auto_login_user, "/notes/bulk-trash", {"ids": [str(other.pk)]})
    assert Note.objects.filter(pk=other.pk).exists()
    post_json(auto_login_user, "/notes/bulk-trash", {"ids": []})
    assert flash(auto_login_user, inertia_headers)["error"] == "Selecciona al menos una nota."


def test_single_delete_also_offers_undo(auto_login_user, user, inertia_headers):
    note = Note.objects.create(owner=user, title="Una")
    auto_login_user.delete(f"/notes/{note.pk}/")
    undo = flash(auto_login_user, inertia_headers)["undo"]
    assert undo == {"items": [{"kind": "note", "id": str(note.pk)}]}


def test_undo_restores_through_the_trash_bulk_endpoint(auto_login_user, user):
    note = Note.objects.create(owner=user, title="Una")
    auto_login_user.delete(f"/notes/{note.pk}/")
    assert not Note.objects.filter(pk=note.pk).exists()
    response = post_json(
        auto_login_user,
        "/trash/bulk",
        {"action": "restore", "items": [{"kind": "note", "id": str(note.pk)}]},
        HTTP_REFERER="http://testserver/notes/?q=a",
    )
    assert Note.objects.filter(pk=note.pk).exists()
    assert (
        response["Location"] == "http://testserver/notes/?q=a"
    )  # vuelve a la lista de donde se borró
