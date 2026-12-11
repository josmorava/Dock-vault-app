"""Selección múltiple en Documentos (spec 04): varios documentos a la papelera de una vez."""

import pytest

from apps.core import bulk
from apps.core.storage import validate_upload
from apps.core.tests import files as f
from apps.documents import services
from apps.documents.models import Category, Document
from apps.users.models import Activity
from conftest import post_json

pytestmark = pytest.mark.django_db


def add_doc(owner, name):
    uploaded = f.upload("p.png", f.png_bytes())
    return services.build_document(
        owner,
        uploaded,
        validate_upload(uploaded),
        name=name,
        category=Category.objects.get(owner=owner, code="identity"),
        tags=[],
    )


def send(client, ids, headers=None):
    return post_json(
        client, "/documents/bulk-trash", {"ids": [str(i) for i in ids]}, **(headers or {})
    )


def flash(client, headers):
    return client.get("/documents/", **headers).json()["props"]["flash"]


def test_moves_the_selected_documents_to_the_trash(auto_login_user, user, inertia_headers):
    a, b, keep = add_doc(user, "A"), add_doc(user, "B"), add_doc(user, "Sigue")
    response = send(auto_login_user, [a.pk, b.pk])
    assert response.status_code == 302
    assert list(Document.objects.filter(owner=user)) == [keep]
    assert Document.all_objects.trashed().filter(owner=user).count() == 2
    assert (
        flash(auto_login_user, inertia_headers)["success"]
        == "2 documentos movidos a la papelera. Puedes restaurarlos durante 30 días."
    )
    assert Activity.objects.filter(owner=user, action="document_trashed").count() == 2


def test_one_document_uses_the_singular(auto_login_user, user, inertia_headers):
    send(auto_login_user, [add_doc(user, "A").pk])
    assert (
        flash(auto_login_user, inertia_headers)["success"]
        == "1 documento movido a la papelera. Puedes restaurarlo durante 30 días."
    )


def test_someone_elses_documents_are_ignored(auto_login_user, create_user, user):
    other = add_doc(create_user("otra@example.com"), "Ajeno")
    mine = add_doc(user, "Mío")
    send(auto_login_user, [other.pk, mine.pk])
    assert Document.objects.filter(pk=other.pk).exists()  # el ajeno no se toca
    assert not Document.objects.filter(pk=mine.pk).exists()


def test_nothing_selected_is_an_error(auto_login_user, inertia_headers):
    send(auto_login_user, [])
    assert flash(auto_login_user, inertia_headers)["error"] == "Selecciona al menos un documento."


def test_bad_json_is_rejected(auto_login_user):
    response = auto_login_user.post(
        "/documents/bulk-trash", data="no es json", content_type="application/json"
    )
    assert response.status_code == 400


def test_it_returns_to_the_list_the_request_came_from(auto_login_user, user):
    doc = add_doc(user, "A")
    response = send(
        auto_login_user, [doc.pk], {"HTTP_REFERER": "http://testserver/documents/?q=a&page=2"}
    )
    assert response["Location"] == "http://testserver/documents/?q=a&page=2"
    other = send(auto_login_user, [], {"HTTP_REFERER": "http://evil.example/x"})
    assert other["Location"] == "/documents/"


def test_read_ids_filters_dedupes_and_caps():
    good = "7452dc48-4d09-408a-bb1f-911693995a4e"
    assert [str(i) for i in bulk.read_ids([good, good, "x", 3, None])] == [good]
    assert bulk.read_ids("no es lista") == []
    many = [f"00000000-0000-4000-8000-{n:012d}" for n in range(300)]
    assert len(bulk.read_ids(many)) == bulk.MAX_BULK


def test_undo_payload_lists_what_was_moved(auto_login_user, user, inertia_headers):
    a, b = add_doc(user, "A"), add_doc(user, "B")
    send(auto_login_user, [a.pk, b.pk])
    undo = flash(auto_login_user, inertia_headers)["undo"]
    assert sorted(i["id"] for i in undo["items"]) == sorted([str(a.pk), str(b.pk)])
    assert {i["kind"] for i in undo["items"]} == {"document"}
