"""Reverso opcional de una foto (spec 02 §14, paso 2.10): al subir, desde el detalle, verlo, descargarlo y quitarlo."""

import io
import logging

import pytest
from PIL import Image

from apps.core.tests import files as f
from apps.documents.models import Category, Document

pytestmark = pytest.mark.django_db


@pytest.fixture
def identity(user):
    return Category.objects.get(owner=user, code="identity")


def form(category, **extra):
    return {
        "name": "Cédula",
        "category": str(category.id),
        "note": "",
        "expiration_date": "",
        **extra,
    }


def props(client, headers, url="/documents/"):
    return client.get(url, **headers).json()["props"]


def upload_photo(client, category, back=None):
    payload = {"file": f.upload("frente.png", f.png_bytes()), **form(category)}
    if back is not None:
        payload["back"] = back
    return client.post("/documents/", payload)


def test_a_photo_can_be_uploaded_with_its_back_as_a_clean_jpeg(
    auto_login_user, user, identity, caplog
):
    with caplog.at_level(logging.INFO, logger="docvault"):
        response = upload_photo(auto_login_user, identity, f.upload("reverso.heic", f.heic_bytes()))
    assert response.status_code == 302
    doc = Document.objects.get(owner=user)
    assert doc.back and doc.back.name.startswith(f"{user.id}/{doc.id}/back")
    image = Image.open(io.BytesIO(doc.back.read()))
    assert image.format == "JPEG" and not image.getexif()  # HEIC convertido y sin metadatos
    assert "back=yes" in caplog.text


def test_without_back_nothing_changes(auto_login_user, user, identity):
    upload_photo(auto_login_user, identity)
    assert not Document.objects.get(owner=user).back


@pytest.mark.parametrize(
    "front, back, error",
    [
        (("a.pdf", f.pdf_bytes), ("b.png", f.png_bytes), "Solo las fotos pueden tener reverso."),
        (
            ("a.png", f.png_bytes),
            ("b.pdf", f.pdf_bytes),
            "El reverso tiene que ser una foto (JPG, PNG o HEIC).",
        ),
        (
            ("a.png", f.png_bytes),
            ("b.png", f.corrupt_png_bytes),
            None,
        ),  # el error de cualquier archivo dañado
    ],
)
def test_invalid_back_rejects_the_whole_upload(
    auto_login_user, user, identity, inertia_headers, front, back, error
):
    payload = {
        "file": f.upload(front[0], front[1]()),
        "back": f.upload(back[0], back[1]()),
        **form(identity),
    }
    auto_login_user.post("/documents/", payload)
    assert not Document.objects.filter(owner=user).exists()
    errors = props(auto_login_user, inertia_headers)["errors"]
    assert "upload.back" in errors and (error is None or errors["upload.back"] == error)


def test_detail_says_whether_it_has_or_can_have_a_back(
    auto_login_user, user, identity, inertia_headers
):
    upload_photo(auto_login_user, identity, f.upload("r.jpg", f.jpeg_bytes()))
    doc = Document.objects.get(owner=user)
    document = props(auto_login_user, inertia_headers, f"/documents/{doc.pk}/")["document"]
    assert document["has_back"] is True and document["can_have_back"] is True


def test_back_is_served_only_to_its_owner(auto_login_user, user, identity, client_for, create_user):
    upload_photo(auto_login_user, identity, f.upload("r.jpg", f.jpeg_bytes()))
    doc = Document.objects.get(owner=user)
    shown = auto_login_user.get(f"/documents/{doc.pk}/back")
    assert shown.status_code == 200 and shown["Content-Type"] == "image/jpeg"
    assert (
        shown["Cache-Control"] == "private, no-store" and "inline" in shown["Content-Disposition"]
    )
    downloaded = auto_login_user.get(f"/documents/{doc.pk}/back?download=1")
    assert "attachment" in downloaded["Content-Disposition"]
    stranger = client_for(create_user(email="otra@example.com"))
    assert stranger.get(f"/documents/{doc.pk}/back").status_code == 404


def test_a_document_without_back_answers_404(auto_login_user, user, identity):
    upload_photo(auto_login_user, identity)
    doc = Document.objects.get(owner=user)
    assert auto_login_user.get(f"/documents/{doc.pk}/back").status_code == 404


def test_add_change_and_remove_the_back_from_the_detail(
    auto_login_user, user, identity, django_capture_on_commit_callbacks
):
    upload_photo(auto_login_user, identity)
    doc = Document.objects.get(owner=user)
    url = f"/documents/{doc.pk}/back"

    response = auto_login_user.post(url, {"back": f.upload("r.png", f.png_bytes())})
    assert response.status_code == 302 and response["Location"] == f"/documents/{doc.pk}/"
    doc.refresh_from_db()
    first = doc.back.name
    assert first

    with django_capture_on_commit_callbacks(execute=True):
        auto_login_user.post(url, {"back": f.upload("r2.jpg", f.jpeg_bytes(color=(200, 10, 10)))})
    doc.refresh_from_db()
    assert doc.back.name != first and not doc.back.storage.exists(first)  # el anterior se borra

    second = doc.back.name
    with django_capture_on_commit_callbacks(execute=True):
        auto_login_user.delete(url)
    doc.refresh_from_db()
    assert not doc.back and not doc.file.storage.exists(second)


def test_a_pdf_cannot_get_a_back_from_the_detail(auto_login_user, user, identity, inertia_headers):
    auto_login_user.post(
        "/documents/", {"file": f.upload("a.pdf", f.pdf_bytes()), **form(identity)}
    )
    doc = Document.objects.get(owner=user)
    auto_login_user.post(f"/documents/{doc.pk}/back", {"back": f.upload("r.png", f.png_bytes())})
    doc.refresh_from_db()
    assert not doc.back
    assert (
        props(auto_login_user, inertia_headers)["errors"]["back.back"]
        == "Solo las fotos pueden tener reverso."
    )


def test_deleting_the_document_deletes_its_back(
    auto_login_user, user, identity, django_capture_on_commit_callbacks
):
    upload_photo(auto_login_user, identity, f.upload("r.png", f.png_bytes()))
    doc = Document.objects.get(owner=user)
    name = doc.back.name
    auto_login_user.delete(f"/documents/{doc.pk}/")  # a la papelera: el reverso sigue
    assert doc.back.storage.exists(name)
    with django_capture_on_commit_callbacks(execute=True):
        auto_login_user.delete(f"/trash/document/{doc.pk}")  # eliminar para siempre
    assert not doc.back.storage.exists(name)


def test_replacing_the_photo_with_a_pdf_removes_the_back(
    auto_login_user, user, identity, django_capture_on_commit_callbacks
):
    upload_photo(auto_login_user, identity, f.upload("r.png", f.png_bytes()))
    doc = Document.objects.get(owner=user)
    name = doc.back.name
    with django_capture_on_commit_callbacks(execute=True):
        auto_login_user.post(
            f"/documents/{doc.pk}/replace", {"file": f.upload("a.pdf", f.pdf_bytes())}
        )
    doc.refresh_from_db()
    assert doc.file_type == "application/pdf" and not doc.back and not doc.file.storage.exists(name)


def test_replacing_the_photo_with_another_photo_keeps_the_back(auto_login_user, user, identity):
    upload_photo(auto_login_user, identity, f.upload("r.png", f.png_bytes()))
    doc = Document.objects.get(owner=user)
    name = doc.back.name
    auto_login_user.post(
        f"/documents/{doc.pk}/replace", {"file": f.upload("b.jpg", f.jpeg_bytes())}
    )
    doc.refresh_from_db()
    assert doc.back.name == name
