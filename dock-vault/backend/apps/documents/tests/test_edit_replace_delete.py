"""Editar, reemplazar archivo, favorito y eliminar (paso 2.5): datos, archivos en disco y consola."""

import logging
from datetime import date
from unittest import mock

import pytest

from apps.core.storage import validate_upload
from apps.core.tests import files as f
from apps.documents import services
from apps.documents.models import Category, Document, Tag
from conftest import post_json

pytestmark = pytest.mark.django_db

MISSING = "00000000-0000-4000-8000-000000000000"


@pytest.fixture
def identity(user):
    return Category.objects.get(owner=user, code="identity")


@pytest.fixture
def health(user):
    return Category.objects.get(owner=user, code="health")


def add_doc(owner, category, name="Pasaporte", data=None, filename="pasaporte.pdf", **extra):
    uploaded = f.upload(filename, data or f.pdf_bytes())
    return services.build_document(
        owner,
        uploaded,
        validate_upload(uploaded),
        name=name,
        category=category,
        tags=extra.pop("tags", []),
        **extra,
    )


def stored(doc):
    """Archivos que el documento guarda en el almacenamiento (nombre → existe)."""
    fields = [doc.file, doc.thumbnail, doc.preview]
    return {fld.name: fld.storage.exists(fld.name) for fld in fields if fld and fld.name}


def folder(doc):
    return sorted(doc.file.storage.listdir(f"{doc.owner_id}/{doc.id}")[1])


def shown(client, headers, pk):
    """Lo que la página de detalle recibe tras la acción (aviso y errores de un solo uso)."""
    return client.get(f"/documents/{pk}/", **headers).json()["props"]


def edit_body(cat, **extra):
    return {
        "name": "Pasaporte nuevo",
        "category": str(cat.id),
        "tags": [],
        "note": "",
        "expiration_date": None,
        **extra,
    }


# --- editar ----------------------------------------------------------------


def test_edit_updates_everything_and_reuses_tags(
    auto_login_user, user, identity, health, inertia_headers, caplog
):
    Tag.objects.create(owner=user, name="Viaje")
    doc = add_doc(user, identity, tags=["viejo"])
    body = edit_body(
        health,
        tags=["viaje", "Nuevo"],
        note="Renovar",
        expiration_date="2027-05-01",
    )
    with caplog.at_level(logging.INFO, logger="docvault"):
        response = post_json(
            auto_login_user, f"/documents/{doc.id}/", body, method="put", **inertia_headers
        )
    assert response.status_code == 303 and response["Location"] == f"/documents/{doc.id}/"
    doc.refresh_from_db()
    assert (doc.name, doc.category, doc.note) == ("Pasaporte nuevo", health, "Renovar")
    assert doc.expiration_date == date(2027, 5, 1)
    assert sorted(doc.tags.values_list("name", flat=True)) == [
        "Nuevo",
        "Viaje",
    ]  # reutiliza «Viaje»
    assert Tag.objects.filter(owner=user, name__iexact="viaje").count() == 1
    assert (
        shown(auto_login_user, inertia_headers, doc.id)["flash"]["success"] == "Cambios guardados."
    )
    assert "documents :: edit :: user=user@example.com :: documento actualizado" in caplog.text
    assert "changes=name,category,note,expiration_date,tags" in caplog.text


def test_edit_can_clear_the_expiration_date_and_logs_no_changes(
    auto_login_user, user, identity, inertia_headers, caplog
):
    doc = add_doc(user, identity, expiration_date=date(2027, 1, 1), name="Pasaporte nuevo")
    with caplog.at_level(logging.INFO, logger="docvault"):
        post_json(
            auto_login_user,
            f"/documents/{doc.id}/",
            edit_body(identity, expiration_date=""),
            method="put",
            **inertia_headers,
        )
    doc.refresh_from_db()
    assert doc.expiration_date is None
    assert "changes=expiration_date" in caplog.text


@pytest.mark.parametrize(
    ("override", "field"),
    [
        ({"name": ""}, "edit.name"),
        ({"name": "   "}, "edit.name"),
        ({"category": ""}, "edit.category"),
        ({"category": "no-es-uuid"}, "edit.category"),
        ({"expiration_date": "31/12/2026"}, "edit.expiration_date"),
        ({"tags": [f"t{i}" for i in range(11)]}, "edit.tags"),
        ({"tags": ["x" * 51]}, "edit.tags"),
    ],
)
def test_invalid_edit_changes_nothing_and_explains_why(
    auto_login_user, user, identity, inertia_headers, caplog, override, field
):
    doc = add_doc(user, identity, name="Original")
    body = edit_body(identity, **override)
    with caplog.at_level(logging.WARNING, logger="docvault"):
        post_json(auto_login_user, f"/documents/{doc.id}/", body, method="put", **inertia_headers)
    doc.refresh_from_db()
    assert doc.name == "Original" and doc.tags.count() == 0
    props = shown(auto_login_user, inertia_headers, doc.id)
    assert field in props["errors"] and props["flash"]["error"]
    assert "documents :: edit" in caplog.text and "causa=" in caplog.text


def test_someone_elses_category_is_rejected_on_edit(
    auto_login_user, user, create_user, identity, inertia_headers, caplog
):
    other = Category.objects.create(owner=create_user("otro@example.com"), name="Ajena")
    doc = add_doc(user, identity)
    with caplog.at_level(logging.WARNING, logger="docvault"):
        post_json(
            auto_login_user,
            f"/documents/{doc.id}/",
            edit_body(other),
            method="put",
            **inertia_headers,
        )
    doc.refresh_from_db()
    assert doc.category == identity and "causa=invalid_category" in caplog.text


def test_edit_needs_a_json_body(auto_login_user, user, identity):
    doc = add_doc(user, identity)
    response = auto_login_user.put(
        f"/documents/{doc.id}/", data="no es json", content_type="application/json"
    )
    assert response.status_code == 400


# --- favorito --------------------------------------------------------------


def test_favorite_toggles_and_logs(auto_login_user, user, identity, inertia_headers, caplog):
    doc = add_doc(user, identity)
    with caplog.at_level(logging.INFO, logger="docvault"):
        first = post_json(auto_login_user, f"/documents/{doc.id}/favorite", {}, **inertia_headers)
        doc.refresh_from_db()
        assert doc.is_favorite is True and first["Location"] == f"/documents/{doc.id}/"
        post_json(auto_login_user, f"/documents/{doc.id}/favorite", {}, **inertia_headers)
    doc.refresh_from_db()
    assert doc.is_favorite is False
    assert "marcado como favorito" in caplog.text and "quitado de favoritos" in caplog.text


# --- reemplazar archivo ----------------------------------------------------


def replace(client, pk, name, data, **headers):
    return client.post(f"/documents/{pk}/replace", {"file": f.upload(name, data)}, **headers)


def test_replace_swaps_file_thumbnail_and_metadata_but_keeps_the_rest(
    auto_login_user, user, identity, inertia_headers, caplog, django_capture_on_commit_callbacks
):
    doc = add_doc(user, identity, "Pasaporte", note="Mi nota", tags=["viaje"])
    old = stored(doc)
    assert len(old) == 2  # archivo + miniatura
    png = f.png_bytes()
    with caplog.at_level(logging.INFO, logger="docvault"):
        with django_capture_on_commit_callbacks(execute=False) as callbacks:
            response = replace(auto_login_user, doc.id, "nuevo.png", png, **inertia_headers)
        # Antes de confirmar la transacción lo anterior sigue en disco…
        assert all(doc.file.storage.exists(name) for name in old)
        for callback in callbacks:
            callback()
    assert response.status_code == 302 and response["Location"] == f"/documents/{doc.id}/"
    # …y después ya no está
    assert not any(doc.file.storage.exists(name) for name in old)

    doc.refresh_from_db()
    assert (doc.name, doc.note, [t.name for t in doc.tags.all()]) == (
        "Pasaporte",
        "Mi nota",
        ["viaje"],
    )
    assert (doc.original_filename, doc.file_type, doc.file_size) == (
        "nuevo.png",
        "image/png",
        len(png),
    )
    assert doc.sha256 and all(stored(doc).values()) and len(stored(doc)) == 2
    assert not set(old) & set(stored(doc))  # nombres nuevos: nada se pisa
    assert (
        shown(auto_login_user, inertia_headers, doc.id)["flash"]["success"]
        == "Archivo reemplazado."
    )
    assert (
        "documents :: replace" in caplog.text and "archivo reemplazado correctamente" in caplog.text
    )
    assert "old_type=application/pdf" in caplog.text and "new_type=image/png" in caplog.text
    assert len(folder(doc)) == 2  # sin huérfanos


def test_replacing_with_a_file_without_thumbnail_removes_the_old_thumbnail(
    auto_login_user, user, identity, inertia_headers, django_capture_on_commit_callbacks
):
    doc = add_doc(user, identity)
    with django_capture_on_commit_callbacks(execute=True):
        replace(auto_login_user, doc.id, "contrato.docx", f.ooxml_bytes("docx"), **inertia_headers)
    doc.refresh_from_db()
    assert doc.file_type.endswith("wordprocessingml.document") and not doc.thumbnail
    assert len(folder(doc)) == 1


def test_replace_handles_the_heic_preview_both_ways(
    auto_login_user, user, identity, inertia_headers, django_capture_on_commit_callbacks
):
    doc = add_doc(user, identity, data=f.heic_bytes(), filename="foto.heic")
    assert doc.preview
    with django_capture_on_commit_callbacks(execute=True):
        replace(
            auto_login_user, doc.id, "otra.heic", f.heic_bytes(size=(900, 600)), **inertia_headers
        )
    doc.refresh_from_db()
    assert doc.preview and len(folder(doc)) == 3  # archivo + miniatura + vista previa
    with django_capture_on_commit_callbacks(execute=True):
        replace(auto_login_user, doc.id, "foto.png", f.png_bytes(), **inertia_headers)
    doc.refresh_from_db()
    assert not doc.preview and len(folder(doc)) == 2


def test_replacing_with_the_same_file_is_rejected(
    auto_login_user, user, identity, inertia_headers, caplog
):
    data = f.pdf_bytes()
    doc = add_doc(user, identity, data=data)
    before = (stored(doc), folder(doc))
    with caplog.at_level(logging.WARNING, logger="docvault"):
        replace(auto_login_user, doc.id, "copia.pdf", data, **inertia_headers)
    assert (stored(doc), folder(doc)) == before
    assert "causa=same_file" in caplog.text
    props = shown(auto_login_user, inertia_headers, doc.id)
    assert "replace.file" in props["errors"]


@pytest.mark.parametrize(
    ("name", "data", "causa"),
    [
        ("vacio.pdf", b"", "empty_file"),
        ("notas.txt", b"hola", "bad_extension"),
        ("factura.pdf", f.exe_bytes(), "content_mismatch"),
        ("rota.png", f.corrupt_png_bytes(), "corrupt_image"),
    ],
)
def test_a_rejected_replacement_leaves_the_document_untouched(
    auto_login_user, user, identity, inertia_headers, caplog, name, data, causa
):
    doc = add_doc(user, identity)
    before = (stored(doc), folder(doc), doc.sha256)
    with caplog.at_level(logging.WARNING, logger="docvault"):
        replace(auto_login_user, doc.id, name, data, **inertia_headers)
    doc.refresh_from_db()
    assert (stored(doc), folder(doc), doc.sha256) == before and all(stored(doc).values())
    assert f"causa={causa}" in caplog.text and "documents :: replace" in caplog.text
    assert "replace.file" in shown(auto_login_user, inertia_headers, doc.id)["errors"]


def test_replace_without_a_file_is_rejected(
    auto_login_user, user, identity, inertia_headers, caplog
):
    doc = add_doc(user, identity)
    with caplog.at_level(logging.WARNING, logger="docvault"):
        auto_login_user.post(f"/documents/{doc.id}/replace", {}, **inertia_headers)
    assert "causa=no_file" in caplog.text


def test_replace_warns_when_the_file_is_already_another_document(
    auto_login_user, user, identity, inertia_headers
):
    other = add_doc(user, identity, "Cédula", data=f.png_bytes(), filename="c.png")
    doc = add_doc(user, identity, "Pasaporte")
    replace(auto_login_user, doc.id, "d.png", f.png_bytes(), **inertia_headers)
    flash = shown(auto_login_user, inertia_headers, doc.id)["flash"]["success"]
    assert other.name in flash and flash.startswith("Archivo reemplazado.")


def test_a_failure_halfway_cleans_up_the_new_files_and_keeps_the_old_ones(
    auto_login_user, user, identity, inertia_headers, caplog, django_capture_on_commit_callbacks
):
    doc = add_doc(user, identity)
    before = (stored(doc), folder(doc), doc.sha256)
    boom = RuntimeError("disco lleno")
    with (
        caplog.at_level(logging.ERROR, logger="docvault"),
        django_capture_on_commit_callbacks(execute=True),
        mock.patch("apps.core.storage.make_jpeg", side_effect=boom),
    ):
        replace(auto_login_user, doc.id, "nuevo.png", f.png_bytes(), **inertia_headers)
    doc.refresh_from_db()
    assert (stored(doc), folder(doc), doc.sha256) == before and all(stored(doc).values())
    assert (
        "causa=storage_error" in caplog.text and "no se pudo reemplazar el archivo" in caplog.text
    )
    assert shown(auto_login_user, inertia_headers, doc.id)["flash"]["error"]


# --- eliminar --------------------------------------------------------------


def test_delete_moves_the_document_to_the_trash_and_keeps_its_files(
    auto_login_user, user, identity, inertia_headers, caplog, django_capture_on_commit_callbacks
):
    doc = add_doc(user, identity, tags=["viaje"])
    names = stored(doc)
    storage = doc.file.storage
    with caplog.at_level(logging.INFO, logger="docvault"):
        with django_capture_on_commit_callbacks(execute=True):
            response = auto_login_user.delete(f"/documents/{doc.id}/", **inertia_headers)
    assert response.status_code == 303 and response["Location"] == "/documents/"
    assert not Document.objects.filter(pk=doc.pk).exists()  # ya no se ve en ningún sitio
    trashed = Document.all_objects.get(pk=doc.pk)
    assert trashed.deleted_at is not None
    assert all(storage.exists(n) for n in names)  # los archivos siguen ahí durante 30 días
    assert list(trashed.tags.values_list("name", flat=True)) == ["viaje"]
    flash = auto_login_user.get("/documents/", **inertia_headers).json()["props"]["flash"]
    assert flash["success"] == "Documento movido a la papelera. Puedes restaurarlo durante 30 días."
    assert auto_login_user.get(f"/documents/{doc.id}/").status_code == 404
    assert "documents :: delete" in caplog.text and "movido a la papelera" in caplog.text


# --- privacidad ------------------------------------------------------------


def call(client, method, url, headers):
    """Llama a la ruta con el cuerpo que corresponde (JSON, o multipart con un archivo para «replace»)."""
    if url.endswith("/replace"):
        return client.post(url, {"file": f.upload("x.png", f.png_bytes())}, **headers)
    return getattr(client, method)(url, data="{}", content_type="application/json", **headers)


@pytest.mark.parametrize(
    ("method", "suffix"),
    [("put", "/"), ("delete", "/"), ("post", "/replace"), ("post", "/favorite")],
)
def test_someone_elses_document_cannot_be_changed(
    client_for, create_user, identity, inertia_headers, caplog, method, suffix
):
    ana, luis = create_user("ana@example.com"), create_user("luis@example.com")
    doc = add_doc(ana, identity, name="De Ana")
    before = (stored(doc), doc.name)
    with caplog.at_level(logging.WARNING, logger="docvault"):
        response = call(client_for(luis), method, f"/documents/{doc.id}{suffix}", inertia_headers)
    assert response.status_code == 404
    doc.refresh_from_db()
    assert (stored(doc), doc.name) == before and Document.objects.filter(pk=doc.pk).exists()
    assert "causa=not_found" in caplog.text and "user=luis@example.com" in caplog.text


def test_unknown_documents_are_404_and_anonymous_users_go_to_login(client_for, user, identity):
    for method, suffix in (
        ("put", "/"),
        ("delete", "/"),
        ("post", "/replace"),
        ("post", "/favorite"),
    ):
        response = getattr(client_for(), method)(f"/documents/{user.id and MISSING}{suffix}")
        assert response.status_code == 302 and response["Location"].startswith("/login")
