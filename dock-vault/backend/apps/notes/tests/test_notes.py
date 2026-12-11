"""Módulo Notas (paso 3.1): crear, validar, editar, eliminar, aislamiento, búsqueda, paginación y logs."""

import logging

import pytest

from apps.notes.models import Note
from conftest import post_json

pytestmark = pytest.mark.django_db

MISSING = "00000000-0000-4000-8000-000000000000"
PARTIAL = {
    "HTTP_X_INERTIA_PARTIAL_DATA": "notes,pagination,filters",
    "HTTP_X_INERTIA_PARTIAL_COMPONENT": "Notes/Index",
}


def props_of(client, headers, query="", partial=False):
    extra = PARTIAL if partial else {}
    return client.get(f"/notes/{query}", **headers, **extra).json()["props"]


def titles(props):
    return [n["title"] for n in props["notes"]]


def add_note(owner, title="Nota", content=""):
    return Note.objects.create(owner=owner, title=title, content=content)


def create(client, headers, **body):
    return post_json(client, "/notes/", {"title": "Hola", "content": "Texto", **body}, **headers)


# --- crear -----------------------------------------------------------------


def test_create_saves_the_note_and_shows_a_notice(auto_login_user, user, inertia_headers):
    response = create(
        auto_login_user, inertia_headers, title="  Pagar   luz ", content="Antes del 5"
    )
    assert response.status_code == 302 and response["Location"] == "/notes/"
    note = Note.objects.get(owner=user)
    assert (note.title, note.content) == ("Pagar luz", "Antes del 5")  # espacios normalizados
    assert props_of(auto_login_user, inertia_headers)["flash"]["success"] == "Nota creada."


def test_content_is_optional_and_line_breaks_are_unified(auto_login_user, user, inertia_headers):
    create(auto_login_user, inertia_headers, title="Solo título", content=None)
    create(auto_login_user, inertia_headers, title="Con líneas", content="uno\r\ndos\rtres")
    by_title = {n.title: n.content for n in Note.objects.filter(owner=user)}
    assert by_title == {"Solo título": "", "Con líneas": "uno\ndos\ntres"}


@pytest.mark.parametrize(
    ("override", "field"),
    [
        ({"title": ""}, "note.title"),
        ({"title": "   "}, "note.title"),
        ({"title": "x" * 256}, "note.title"),
        ({"content": "x" * 20_001}, "note.content"),
    ],
)
def test_invalid_note_is_not_saved_and_explains_why(
    auto_login_user, user, inertia_headers, caplog, override, field
):
    with caplog.at_level(logging.WARNING, logger="docvault"):
        create(auto_login_user, inertia_headers, **override)
    assert Note.objects.count() == 0
    props = props_of(auto_login_user, inertia_headers)
    assert field in props["errors"] and props["flash"]["error"]
    assert "notes :: create" in caplog.text and "causa=invalid_form" in caplog.text


def test_the_limits_are_accepted_exactly(auto_login_user, user, inertia_headers):
    create(auto_login_user, inertia_headers, title="t" * 255, content="c" * 20_000)
    assert Note.objects.filter(owner=user).count() == 1


def test_a_broken_json_body_is_a_400(auto_login_user, inertia_headers):
    response = auto_login_user.post(
        "/notes/", data="{no es json", content_type="application/json", **inertia_headers
    )
    assert response.status_code == 400


def test_anonymous_users_are_sent_to_login(client):
    assert client.get("/notes/").status_code == 302
    assert post_json(client, "/notes/", {"title": "x"}).status_code == 302


# --- editar y eliminar -----------------------------------------------------


def test_edit_updates_the_note_and_logs_what_changed(
    auto_login_user, user, inertia_headers, caplog
):
    note = add_note(user, "Antes", "viejo")
    with caplog.at_level(logging.INFO, logger="docvault"):
        response = post_json(
            auto_login_user,
            f"/notes/{note.id}/",
            {"title": "Después", "content": "viejo"},
            method="put",
            **inertia_headers,
        )
    assert response.status_code == 303
    note.refresh_from_db()
    assert (note.title, note.content) == ("Después", "viejo")
    assert "notes :: edit :: user=user@example.com :: nota actualizada" in caplog.text
    assert "changes=title" in caplog.text
    assert props_of(auto_login_user, inertia_headers)["flash"]["success"] == "Cambios guardados."


def test_invalid_edit_changes_nothing(auto_login_user, user, inertia_headers):
    note = add_note(user, "Original", "texto")
    post_json(
        auto_login_user, f"/notes/{note.id}/", {"title": " "}, method="put", **inertia_headers
    )
    note.refresh_from_db()
    assert note.title == "Original"
    assert "note.title" in props_of(auto_login_user, inertia_headers)["errors"]


def test_delete_removes_only_that_note(auto_login_user, user, inertia_headers, caplog):
    keep, gone = add_note(user, "Queda"), add_note(user, "Se va")
    with caplog.at_level(logging.INFO, logger="docvault"):
        response = auto_login_user.delete(f"/notes/{gone.id}/", **inertia_headers)
    assert response.status_code == 303
    assert list(Note.objects.filter(owner=user)) == [keep]
    assert Note.all_objects.get(pk=gone.pk).deleted_at is not None  # en la papelera, no borrada
    assert "notes :: delete" in caplog.text and "movida a la papelera" in caplog.text
    assert (
        props_of(auto_login_user, inertia_headers)["flash"]["success"]
        == "Nota movida a la papelera. Puedes restaurarla durante 30 días."
    )


def test_unknown_note_is_a_404(auto_login_user, inertia_headers):
    assert auto_login_user.delete(f"/notes/{MISSING}/", **inertia_headers).status_code == 404


# --- aislamiento -----------------------------------------------------------


def test_someone_elses_note_cannot_be_edited_or_deleted(
    client_for, create_user, inertia_headers, caplog
):
    ana, luis = create_user("ana@example.com"), create_user("luis@example.com")
    theirs = add_note(luis, "De Luis", "privado")
    mine = client_for(ana)
    with caplog.at_level(logging.WARNING, logger="docvault"):
        put = post_json(
            mine, f"/notes/{theirs.id}/", {"title": "Mía ahora"}, method="put", **inertia_headers
        )
        delete = mine.delete(f"/notes/{theirs.id}/", **inertia_headers)
    assert put.status_code == 404 and delete.status_code == 404
    theirs.refresh_from_db()
    assert theirs.title == "De Luis"
    assert "causa=not_found" in caplog.text


def test_each_user_lists_only_their_notes(client_for, create_user, inertia_headers):
    ana, luis = create_user("ana@example.com"), create_user("luis@example.com")
    add_note(ana, "Mía")
    add_note(luis, "Ajena")
    props = props_of(client_for(ana), inertia_headers)
    assert titles(props) == ["Mía"] and props["pagination"]["total"] == 1


# --- búsqueda, orden y «Cargar más» ----------------------------------------


def test_search_ignores_case_and_accents_in_title_and_content(
    auto_login_user, user, inertia_headers
):
    add_note(user, "Cédula", "renovar")
    add_note(user, "Otra", "Trámite en la EMBAJADA")
    add_note(user, "Nada", "sin relación")
    assert titles(props_of(auto_login_user, inertia_headers, "?q=CEDULA")) == ["Cédula"]
    assert titles(props_of(auto_login_user, inertia_headers, "?q=embajada")) == ["Otra"]
    props = props_of(auto_login_user, inertia_headers, "?q=xyz")
    assert props["notes"] == [] and props["pagination"]["total"] == 0


def test_default_order_is_last_edited_first(auto_login_user, user, inertia_headers):
    old, new = add_note(user, "Vieja"), add_note(user, "Nueva")
    old.title = "Vieja editada"
    old.save()  # editarla la vuelve la más reciente
    assert titles(props_of(auto_login_user, inertia_headers)) == ["Vieja editada", "Nueva"]
    assert new.pk


def test_order_by_title_ignores_accents_and_case(auto_login_user, user, inertia_headers):
    for title in ("zeta", "Álvaro", "beta", "ñandú", "Nube", "oso"):
        add_note(user, title)
    props = props_of(auto_login_user, inertia_headers, "?sort=title")
    assert titles(props) == ["Álvaro", "beta", "Nube", "ñandú", "oso", "zeta"]  # «ñ» tras «n»
    assert props["filters"]["sort"] == "title"


def test_unknown_sort_and_page_values_are_ignored(auto_login_user, user, inertia_headers):
    add_note(user, "Una")
    props = props_of(auto_login_user, inertia_headers, "?sort=raro&page=zzz")
    assert props["filters"] == {"q": "", "sort": "recent"} and titles(props) == ["Una"]


def test_load_more_pages_without_repeats(auto_login_user, user, inertia_headers):
    for n in range(20):
        add_note(user, f"Nota {n:02d}")
    first = props_of(auto_login_user, inertia_headers)
    assert len(first["notes"]) == 15
    assert first["pagination"] == {"page": 1, "page_size": 15, "total": 20, "has_next": True}
    second = props_of(auto_login_user, inertia_headers, "?page=2", partial=True)
    assert len(second["notes"]) == 5 and second["pagination"]["has_next"] is False
    assert len(set(titles(first) + titles(second))) == 20


def test_a_browser_reload_with_page_keeps_the_loaded_pages(auto_login_user, user, inertia_headers):
    for n in range(20):
        add_note(user, f"Nota {n:02d}")
    props = props_of(auto_login_user, inertia_headers, "?page=2")  # carga completa: las 2 páginas
    assert props["pagination"]["page"] == 2 and len(props["notes"]) == 20


def test_the_notes_prop_is_mergeable_and_carries_the_limits(auto_login_user, user, inertia_headers):
    add_note(user, "Una")
    page = auto_login_user.get("/notes/", **inertia_headers).json()
    assert "notes" in page["mergeProps"]
    assert page["props"]["limits"] == {"title": 255, "content": 20_000}


# --- volver a la lista tal como estaba ------------------------------------


def test_after_an_action_it_returns_to_the_list_with_its_search(
    auto_login_user, user, inertia_headers
):
    response = post_json(
        auto_login_user,
        "/notes/",
        {"title": "Hola"},
        HTTP_REFERER="http://testserver/notes/?q=luz&sort=title",
        **inertia_headers,
    )
    assert response["Location"] == "http://testserver/notes/?q=luz&sort=title"


def test_a_foreign_referer_is_ignored(auto_login_user, user, inertia_headers):
    response = post_json(
        auto_login_user,
        "/notes/",
        {"title": "Hola"},
        HTTP_REFERER="https://malo.example/robar",
        **inertia_headers,
    )
    assert response["Location"] == "/notes/"


# --- el texto es privado ---------------------------------------------------


def test_logs_never_contain_the_title_or_the_content(
    auto_login_user, user, inertia_headers, caplog
):
    secret_title, secret_text = "PasaporteSecreto777", "claveSecreta888"
    with caplog.at_level(logging.DEBUG, logger="docvault"):
        create(auto_login_user, inertia_headers, title=secret_title, content=secret_text)
        note = Note.objects.get(owner=user)
        post_json(
            auto_login_user,
            f"/notes/{note.id}/",
            {"title": secret_title + "x", "content": secret_text},
            method="put",
            **inertia_headers,
        )
        create(auto_login_user, inertia_headers, title="", content=secret_text)  # rechazo
        auto_login_user.delete(f"/notes/{note.id}/", **inertia_headers)
    assert "notes ::" in caplog.text
    assert secret_title not in caplog.text and secret_text not in caplog.text


def test_html_in_a_note_is_stored_as_plain_text(auto_login_user, user, inertia_headers):
    create(auto_login_user, inertia_headers, title="<script>alert(1)</script>", content="<b>x</b>")
    note = Note.objects.get(owner=user)
    assert (note.title, note.content) == ("<script>alert(1)</script>", "<b>x</b>")
    # el JSON lo entrega tal cual: Vue lo pinta con {{ }} (escapado), nunca con v-html
    props = props_of(auto_login_user, inertia_headers)
    assert props["notes"][0]["title"] == "<script>alert(1)</script>"
