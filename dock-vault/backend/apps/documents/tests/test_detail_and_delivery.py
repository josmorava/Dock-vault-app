"""Detalle, descarga y vista en línea (paso 2.4): privacidad, cabeceras y registro en consola."""

import logging
from unittest import mock

import pytest
from django.core.files.storage import FileSystemStorage

from apps.core.tests import files as f
from apps.documents import services
from apps.documents.models import Category, Document
from apps.documents.views import download_filename

pytestmark = pytest.mark.django_db


@pytest.fixture
def identity(user):
    return Category.objects.get(owner=user, code="identity")


def add_doc(owner, category, name="Pasaporte", data=None, filename="pasaporte.pdf", **extra):
    from apps.core.storage import validate_upload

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


def body(response):
    return b"".join(response.streaming_content)


# --- detalle ---------------------------------------------------------------


def test_detail_renders_the_document_for_its_owner(
    auto_login_user, user, identity, inertia_headers
):
    doc = add_doc(user, identity, "Pasaporte", tags=["viaje", "oficial"], note="Renovar en 2027")
    data = auto_login_user.get(f"/documents/{doc.id}/", **inertia_headers).json()
    shown = data["props"]["document"]
    assert data["component"] == "Documents/Show"
    assert shown["id"] == str(doc.id) and shown["name"] == "Pasaporte"
    assert shown["sha256"] == doc.sha256 and len(doc.sha256) == 64
    assert shown["note"] == "Renovar en 2027"
    assert sorted(t["name"] for t in shown["tags"]) == ["oficial", "viaje"]
    assert shown["preview"] == "pdf" and shown["original_filename"] == "pasaporte.pdf"


def test_detail_brings_what_the_edit_and_replace_forms_need(
    auto_login_user, user, identity, inertia_headers
):
    add_doc(user, identity, tags=["viaje"])
    doc = add_doc(user, identity, "Otro", data=f.png_bytes(), filename="o.png")
    props = auto_login_user.get(f"/documents/{doc.id}/", **inertia_headers).json()["props"]
    assert len(props["categories"]) == 8 and props["categories"][0]["name"] == "Identidad"
    assert props["tag_suggestions"] == ["viaje"]
    assert props["upload_limits"]["max_mb"] == 25 and ".pdf" in props["upload_limits"]["extensions"]


@pytest.mark.parametrize(
    ("filename", "data", "expected"),
    [
        ("a.pdf", f.pdf_bytes(), "pdf"),
        ("a.png", f.png_bytes(), "image"),
        ("a.jpg", f.jpeg_bytes(), "image"),
        ("a.heic", f.heic_bytes(), "image"),
        ("a.docx", f.ooxml_bytes("docx"), None),
        ("a.xlsx", f.ooxml_bytes("xlsx"), None),
        ("a.doc", f.ole_bytes(), None),
    ],
)
def test_detail_says_what_can_be_previewed(
    auto_login_user, user, identity, inertia_headers, filename, data, expected
):
    doc = add_doc(user, identity, "X", data, filename)
    shown = auto_login_user.get(f"/documents/{doc.id}/", **inertia_headers).json()["props"]
    assert shown["document"]["preview"] == expected


def test_someone_elses_detail_is_404_and_logged(
    client_for, create_user, identity, caplog, inertia_headers
):
    ana, luis = create_user("ana@example.com"), create_user("luis@example.com")
    doc = add_doc(ana, identity)
    with caplog.at_level(logging.WARNING, logger="docvault"):
        response = client_for(luis).get(f"/documents/{doc.id}/", **inertia_headers)
    assert response.status_code == 404
    assert "user=luis@example.com" in caplog.text and "causa=not_found" in caplog.text
    assert f"doc_id={doc.id}" in caplog.text


def test_anonymous_is_sent_to_login(client_for, user, identity):
    doc = add_doc(user, identity)
    for suffix in ("/", "/download", "/file"):
        response = client_for().get(f"/documents/{doc.id}{suffix}")
        assert response.status_code == 302 and response["Location"].startswith("/login")


# --- descarga --------------------------------------------------------------


def test_download_is_an_attachment_with_the_original_name(auto_login_user, user, identity, caplog):
    data = f.pdf_bytes(pages=3)
    doc = add_doc(user, identity, "Cédula", data, "Mi cédula.pdf")
    with caplog.at_level(logging.INFO, logger="docvault"):
        response = auto_login_user.get(f"/documents/{doc.id}/download")
    assert response.status_code == 200 and response["Content-Type"] == "application/pdf"
    assert response["Content-Disposition"].startswith("attachment;")
    assert (
        "c%C3%A9dula.pdf" in response["Content-Disposition"]
    )  # nombre con acento, bien codificado
    assert response["Cache-Control"] == "private, no-store"
    assert response["X-Content-Type-Options"] == "nosniff"
    assert response["X-Frame-Options"] == "DENY"  # la descarga nunca se puede incrustar
    assert body(response) == data
    assert "documents :: download :: user=" in caplog.text and "archivo descargado" in caplog.text


def test_someone_elses_download_is_404(client_for, create_user, identity, caplog):
    ana, luis = create_user("ana@example.com"), create_user("luis@example.com")
    doc = add_doc(ana, identity)
    response = client_for(luis).get(f"/documents/{doc.id}/download")
    assert response.status_code == 404


def test_unknown_document_is_404(auto_login_user):
    response = auto_login_user.get("/documents/00000000-0000-4000-8000-000000000000/download")
    assert response.status_code == 404


def test_download_filename_is_cleaned(user, identity):
    doc = add_doc(user, identity)
    doc.original_filename = "../etc/pass\r\nwd: x\\y.pdf"
    assert download_filename(doc) == "..etcpasswd: xy.pdf"
    doc.original_filename = ""
    assert download_filename(doc) == "Pasaporte.pdf"  # nombre del documento + extensión guardada


def test_a_hostile_filename_cannot_split_the_response_headers(auto_login_user, user, identity):
    doc = add_doc(user, identity)
    Document.objects.filter(pk=doc.pk).update(original_filename='a"\r\nSet-Cookie: x=1.pdf')
    response = auto_login_user.get(f"/documents/{doc.id}/download")
    assert response.status_code == 200
    assert (
        "\r" not in response["Content-Disposition"] and "\n" not in response["Content-Disposition"]
    )
    assert "Set-Cookie" not in response.headers


# --- vista en línea --------------------------------------------------------


def test_pdf_is_shown_inline_and_may_be_framed_by_the_same_origin(auto_login_user, user, identity):
    doc = add_doc(user, identity, data=f.pdf_bytes())
    response = auto_login_user.get(f"/documents/{doc.id}/file")
    assert response["Content-Type"] == "application/pdf"
    assert response["Content-Disposition"].startswith("inline;")
    assert response["X-Frame-Options"] == "SAMEORIGIN"
    assert response["X-Content-Type-Options"] == "nosniff"
    assert response["Cache-Control"] == "private, no-store"


def test_image_is_shown_inline(auto_login_user, user, identity):
    data = f.png_bytes()
    doc = add_doc(user, identity, "Foto", data, "foto.png")
    response = auto_login_user.get(f"/documents/{doc.id}/file")
    assert response["Content-Type"] == "image/png" and body(response) == data
    assert response["Content-Disposition"].startswith("inline;")


def test_heic_is_shown_through_its_jpeg_preview(auto_login_user, user, identity):
    doc = add_doc(user, identity, "Foto iPhone", f.heic_bytes(), "IMG_0001.HEIC")
    response = auto_login_user.get(f"/documents/{doc.id}/file")
    assert response["Content-Type"] == "image/jpeg"
    assert body(response)[:2] == b"\xff\xd8"
    assert "IMG_0001.jpg" in response["Content-Disposition"]
    # y la descarga sigue siendo el original
    original = auto_login_user.get(f"/documents/{doc.id}/download")
    assert body(original) == f.heic_bytes() and "IMG_0001.HEIC" in original["Content-Disposition"]


@pytest.mark.parametrize(
    ("filename", "data"),
    [
        ("a.docx", f.ooxml_bytes("docx")),
        ("a.xlsx", f.ooxml_bytes("xlsx")),
        ("a.doc", f.ole_bytes()),
    ],
)
def test_office_files_are_never_shown_inline(auto_login_user, user, identity, filename, data):
    doc = add_doc(user, identity, "Oficina", data, filename)
    response = auto_login_user.get(f"/documents/{doc.id}/file")
    assert response["Content-Disposition"].startswith("attachment;")
    assert response["X-Frame-Options"] == "DENY"


def test_someone_elses_file_is_404(client_for, create_user, identity):
    ana, luis = create_user("ana@example.com"), create_user("luis@example.com")
    doc = add_doc(ana, identity)
    assert client_for(luis).get(f"/documents/{doc.id}/file").status_code == 404


def test_only_get_is_allowed(auto_login_user, user, identity):
    doc = add_doc(user, identity)
    for suffix in ("/download", "/file"):
        assert auto_login_user.post(f"/documents/{doc.id}{suffix}").status_code == 405


# --- almacenamiento S3 (R2) --------------------------------------------------


def test_with_s3_storage_the_file_is_a_short_signed_redirect(
    auto_login_user, user, identity, settings
):
    settings.USE_S3_STORAGE = True
    doc = add_doc(user, identity, "Cédula", filename="cédula.pdf")
    # El almacenamiento local no conoce `parameters` (el de S3/R2 sí): se simula solo la firma
    with mock.patch.object(
        FileSystemStorage, "url", return_value="https://r2.example/signed?sig=abc"
    ) as signed:
        response = auto_login_user.get(f"/documents/{doc.id}/download")
    assert (
        response.status_code == 302 and response["Location"] == "https://r2.example/signed?sig=abc"
    )
    assert response["Cache-Control"] == "private, no-store"
    params = signed.call_args.kwargs["parameters"]
    assert params["ResponseContentDisposition"].startswith("attachment;")
    assert params["ResponseContentType"] == "application/pdf"
