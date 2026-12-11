import logging

import pytest

from apps.core.tests import files as f
from apps.documents.models import Category, Document, Tag
from conftest import post_json  # noqa: F401

pytestmark = pytest.mark.django_db


@pytest.fixture
def identity(user):
    return Category.objects.get(owner=user, code="identity")


def form(category, name="Mi pasaporte", **extra):
    return {"name": name, "category": str(category.id), "note": "", "expiration_date": "", **extra}


def upload(client, filename, data, fields=None, **kw):
    payload = {"file": f.upload(filename, data), **(fields or {})}
    return client.post("/documents/", payload, **kw)


def flash(client, inertia_headers):
    return client.get("/documents/", **inertia_headers).json()["props"]


def test_successful_upload_creates_everything_and_logs_the_success(
    auto_login_user, user, identity, inertia_headers, caplog
):
    data = f.pdf_bytes()
    with caplog.at_level(logging.INFO, logger="docvault"):
        response = upload(
            auto_login_user,
            "Pasaporte (2026).pdf",
            data,
            form(identity, tags=["Viaje", "oficial"], expiration_date="2027-05-01", note="Hola"),
        )
    assert response.status_code == 302 and response["Location"] == "/documents/"

    doc = Document.objects.get(owner=user)
    assert (doc.name, doc.category, doc.file_type, doc.note) == (
        "Mi pasaporte",
        identity,
        "application/pdf",
        "Hola",
    )
    assert doc.original_filename == "Pasaporte (2026).pdf" and doc.file_size == len(data)
    assert len(doc.sha256) == 64 and str(doc.expiration_date) == "2027-05-01"
    assert doc.file.storage.exists(doc.file.name) and doc.thumbnail.storage.exists(
        doc.thumbnail.name
    )
    assert doc.file.name.startswith(f"{user.id}/{doc.id}/")
    assert sorted(doc.tags.values_list("name", flat=True)) == ["Viaje", "oficial"]

    props = flash(auto_login_user, inertia_headers)
    assert props["flash"]["success"] == "Documento subido."

    line = next(
        r.getMessage() for r in caplog.records if "documento subido correctamente" in r.getMessage()
    )
    assert line.startswith(
        "documents :: upload :: user=user@example.com :: documento subido correctamente :: "
    )
    for expected in (
        f"doc_id={doc.id}",
        'name="Mi pasaporte"',
        "type=application/pdf",
        f"sha256={doc.sha256[:12]}",
        "thumbnail=yes",
        "category=identity",
        "tags=2",
        "ms=",
    ):
        assert expected in line


@pytest.mark.parametrize(
    ("filename", "data", "causa"),
    [
        ("vacio.pdf", b"", "empty_file"),
        ("notas.txt", b"hola", "bad_extension"),
        ("factura.pdf", f.exe_bytes(), "content_mismatch"),
        ("rota.png", f.corrupt_png_bytes(), "corrupt_image"),
    ],
)
def test_rejections_save_nothing_and_log_the_cause(
    auto_login_user, identity, inertia_headers, caplog, filename, data, causa
):
    with caplog.at_level(logging.WARNING, logger="docvault"):
        upload(auto_login_user, filename, data, form(identity))
    assert Document.objects.count() == 0
    props = flash(auto_login_user, inertia_headers)
    assert props["flash"]["error"] and "upload.file" in props["errors"]
    line = next(r.getMessage() for r in caplog.records if "archivo rechazado" in r.getMessage())
    assert f"causa={causa}" in line and f"archivo={filename}" in line.replace('"', "")
    assert [r.levelname for r in caplog.records if "archivo rechazado" in r.getMessage()] == [
        "WARNING"
    ]


def test_too_large_is_rejected_and_logged(
    auto_login_user, identity, settings, caplog, inertia_headers
):
    settings.MAX_UPLOAD_SIZE_MB = 1
    with caplog.at_level(logging.WARNING, logger="docvault"):
        upload(
            auto_login_user, "grande.pdf", f.pdf_bytes() + b"0" * (2 * 1024 * 1024), form(identity)
        )
    assert Document.objects.count() == 0 and "causa=too_large" in caplog.text


def test_no_file_is_rejected(auto_login_user, identity, caplog):
    with caplog.at_level(logging.WARNING, logger="docvault"):
        auto_login_user.post("/documents/", form(identity))
    assert "causa=no_file" in caplog.text and Document.objects.count() == 0


@pytest.mark.parametrize(
    "bad",
    [
        {"name": ""},
        {"name": "   "},
        {"category": ""},
        {"category": "no-es-uuid"},
        {"expiration_date": "31/12/2026"},
    ],
)
def test_invalid_form_is_rejected_with_field_errors(
    auto_login_user, identity, inertia_headers, caplog, bad
):
    with caplog.at_level(logging.WARNING, logger="docvault"):
        upload(auto_login_user, "a.pdf", f.pdf_bytes(), {**form(identity), **bad})
    assert Document.objects.count() == 0
    errors = flash(auto_login_user, inertia_headers)["errors"]
    assert errors and all(key.startswith("upload.") for key in errors)
    assert "causa=invalid_form" in caplog.text and "campos=" in caplog.text


def test_someone_elses_category_is_rejected(auto_login_user, create_user, inertia_headers, caplog):
    other_cat = Category.objects.create(name="Privada", owner=create_user("otro@example.com"))
    with caplog.at_level(logging.WARNING, logger="docvault"):
        upload(auto_login_user, "a.pdf", f.pdf_bytes(), form(other_cat))
    assert Document.objects.count() == 0 and "causa=invalid_category" in caplog.text


def test_more_than_10_tags_are_rejected(auto_login_user, identity, caplog):
    with caplog.at_level(logging.WARNING, logger="docvault"):
        upload(
            auto_login_user,
            "a.pdf",
            f.pdf_bytes(),
            form(identity, tags=[f"t{i}" for i in range(11)]),
        )
    assert Document.objects.count() == 0 and "causa=invalid_form" in caplog.text


def test_tags_are_normalized_and_reused_ignoring_case(auto_login_user, user, identity):
    upload(
        auto_login_user,
        "a.pdf",
        f.pdf_bytes(),
        form(identity, tags=["  Viaje ", "viaje", "", "Casa  grande"]),
    )
    upload(
        auto_login_user, "b.pdf", f.pdf_bytes(pages=3), form(identity, name="Otro", tags=["VIAJE"])
    )
    assert sorted(Tag.objects.filter(owner=user).values_list("name", flat=True)) == [
        "Casa grande",
        "Viaje",
    ]
    assert Document.objects.get(name="Otro").tags.get().name == "Viaje"


def test_duplicate_file_is_kept_with_a_notice(auto_login_user, identity, inertia_headers, caplog):
    data = f.pdf_bytes()
    upload(auto_login_user, "a.pdf", data, form(identity, name="Original"))
    with caplog.at_level(logging.INFO, logger="docvault"):
        upload(auto_login_user, "copia.pdf", data, form(identity, name="Copia"))
    assert Document.objects.count() == 2
    message = flash(auto_login_user, inertia_headers)["flash"]["success"]
    assert "Original" in message and "Ya tenías" in message
    assert "duplicate_of=" in caplog.text


def test_heic_gets_thumbnail_and_preview(auto_login_user, user, identity):
    upload(auto_login_user, "iphone.heic", f.heic_bytes(size=(3000, 2000)), form(identity))
    doc = Document.objects.get(owner=user)
    assert doc.thumbnail and doc.preview and doc.file_type == "image/heic"


def test_word_has_no_thumbnail(auto_login_user, user, identity):
    upload(auto_login_user, "contrato.docx", f.ooxml_bytes("docx"), form(identity))
    assert not Document.objects.get(owner=user).thumbnail


def test_anonymous_cannot_upload(client_for, identity):
    response = upload(client_for(), "a.pdf", f.pdf_bytes(), form(identity))
    assert response.status_code == 302 and response["Location"].startswith("/login")
    assert Document.objects.count() == 0


def test_messages_follow_the_active_language(auto_login_user, identity, inertia_headers):
    auto_login_user.post(
        "/documents/?lang=en-us", {"file": f.upload("vacio.pdf", b""), **form(identity)}
    )
    props = auto_login_user.get("/documents/?lang=en-us", **inertia_headers).json()["props"]
    assert props["errors"]["upload.file"] == "The file is empty."
