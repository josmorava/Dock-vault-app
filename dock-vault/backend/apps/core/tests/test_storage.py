import hashlib
import io
import logging

import pytest
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from PIL import Image

from apps.core import logs, storage
from apps.core.storage import UploadError, safe_filename, validate_upload

from . import files as f

pytestmark = pytest.mark.django_db

VALID = [
    ("foto.jpg", f.jpeg_bytes, "image", "image/jpeg"),
    ("foto.JPEG", f.jpeg_bytes, "image", "image/jpeg"),
    ("captura.png", f.png_bytes, "image", "image/png"),
    ("iphone.heic", f.heic_bytes, "heic", "image/heic"),
    ("pasaporte.pdf", f.pdf_bytes, "pdf", "application/pdf"),
    ("contrato.docx", lambda: f.ooxml_bytes("docx"), "office", storage.DOCX),
    ("cuentas.xlsx", lambda: f.ooxml_bytes("xlsx"), "office", storage.XLSX),
    ("viejo.doc", f.ole_bytes, "office", storage.OLE),
    ("viejo.xls", f.ole_bytes, "office", storage.OLE),
]


@pytest.mark.parametrize(("name", "build", "kind", "mime"), VALID)
def test_valid_files_are_accepted_and_hashed(name, build, kind, mime):
    data = build()
    result = validate_upload(f.upload(name, data))
    assert (result.kind, result.mime) == (kind, mime)
    assert result.size == len(data)
    assert result.sha256 == hashlib.sha256(data).hexdigest()


def rejected(name, data, **kw):
    with pytest.raises(UploadError) as err:
        validate_upload(f.upload(name, data), **kw)
    return err.value


def test_empty_file_is_rejected():
    assert rejected("a.pdf", b"").code == "empty_file"


def test_too_large_is_rejected():
    error = rejected("a.pdf", f.pdf_bytes() + b"0" * (2 * 1024 * 1024), max_mb=1)
    assert error.code == "too_large"
    assert "1 MB" in error.message


def test_extension_not_allowed():
    error = rejected("notas.txt", b"hola")
    assert error.code == "bad_extension" and error.detail["ext"] == ".txt"
    assert rejected("sin_extension", b"hola").detail["ext"] == "(none)"


def test_executable_renamed_as_pdf_is_rejected():
    error = rejected("factura.pdf", f.exe_bytes())
    assert error.code == "content_mismatch"
    assert error.detail["detected"] == "application/x-dosexec"


def test_plain_zip_renamed_as_docx_is_rejected():
    assert rejected("fake.docx", f.plain_zip_bytes()).code == "content_mismatch"


def test_pdf_renamed_as_png_is_rejected():
    assert rejected("fake.png", f.pdf_bytes()).code == "content_mismatch"


def test_corrupt_image_is_rejected():
    assert rejected("rota.png", f.corrupt_png_bytes()).code == "corrupt_image"


def test_error_messages_are_translated():
    from django.utils import translation

    with translation.override("es"):
        assert rejected("a.pdf", b"").message == "El archivo está vacío."
    with translation.override("en-us"):
        assert rejected("a.pdf", b"").message == "The file is empty."


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("../../etc/passwd", "passwd"),
        ("Mi pasaporte (2026).pdf", "Mi_pasaporte_2026.pdf"),
        ("", "file"),
        ("a" * 300 + ".pdf", "a" * 96 + ".pdf"),
    ],
)
def test_safe_filename(raw, expected):
    assert safe_filename(raw) == expected


def jpeg_size(data):
    image = Image.open(io.BytesIO(data))
    assert image.format == "JPEG"
    return image.size


@pytest.mark.parametrize(
    ("name", "build", "kind"),
    [
        ("a.png", f.png_bytes, "image"),
        ("a.jpg", f.jpeg_bytes, "image"),
        ("a.heic", f.heic_bytes, "heic"),
        ("a.pdf", f.pdf_bytes, "pdf"),
    ],
)
def test_thumbnails_are_small_jpegs(name, build, kind):
    data = storage.make_jpeg(f.upload(name, build()), kind)
    assert max(jpeg_size(data)) <= storage.THUMBNAIL_SIZE


def test_heic_preview_is_bigger_than_the_thumbnail():
    data = storage.make_jpeg(
        f.upload("a.heic", f.heic_bytes(size=(3000, 2000))), "heic", storage.PREVIEW_SIZE, 85
    )
    assert 480 < max(jpeg_size(data)) <= storage.PREVIEW_SIZE


def test_transparent_png_gets_a_white_background():
    data = storage.make_jpeg(
        f.upload("a.png", f.png_bytes(mode="RGBA", color=(0, 0, 0, 0))), "image"
    )
    assert Image.open(io.BytesIO(data)).getpixel((5, 5)) == (255, 255, 255)


def test_unreadable_pdf_gives_no_thumbnail_and_logs_an_error(caplog):
    with caplog.at_level(logging.ERROR, logger="docvault"):
        assert storage.make_jpeg(f.upload("a.pdf", b"%PDF-1.4 roto"), "pdf") is None
    assert "core :: thumbnail ::" in caplog.text and "kind=pdf" in caplog.text


def test_office_files_without_text_have_no_thumbnail():
    assert (
        storage.make_jpeg(f.upload("a.docx", f.ooxml_bytes()), "office", extension=".docx") is None
    )
    assert (
        storage.make_jpeg(f.upload("a.xlsx", f.ooxml_bytes("xlsx")), "office", extension=".xlsx")
        is None
    )
    assert storage.make_jpeg(f.upload("a.doc", f.ole_bytes()), "office", extension=".doc") is None


def _non_white_pixels(data):
    image = Image.open(io.BytesIO(data)).convert("L")
    return sum(image.histogram()[:200])


def test_word_files_get_a_page_preview_with_their_text():
    data = storage.make_jpeg(
        f.upload("a.docx", f.docx_with_text_bytes(lines=["Línea con acentos: áéíóú ñ ¿?"] * 5)),
        "office",
        extension=".docx",
    )
    assert max(jpeg_size(data)) <= storage.THUMBNAIL_SIZE
    assert jpeg_size(data)[0] < jpeg_size(data)[1]  # una hoja vertical
    assert _non_white_pixels(data) > 300  # el texto está dibujado, no es una hoja en blanco


def test_excel_files_get_a_grid_preview():
    data = storage.make_jpeg(
        f.upload("a.xlsx", f.xlsx_with_cells_bytes()), "office", extension=".xlsx"
    )
    assert max(jpeg_size(data)) <= storage.THUMBNAIL_SIZE
    assert _non_white_pixels(data) > 300


def test_office_preview_reads_the_cells_of_the_first_sheet():
    import zipfile

    from apps.core import office_preview

    with zipfile.ZipFile(io.BytesIO(f.xlsx_with_cells_bytes())) as zf:
        assert office_preview.read_xlsx(zf) == [
            ["Concepto", "Monto", "", ""],
            ["Alquiler", "450", "", ""],
        ]
    with zipfile.ZipFile(io.BytesIO(f.docx_with_text_bytes("Título", ["uno", "dos"]))) as zf:
        assert office_preview.read_docx(zf) == [("Título", True), ("uno", False), ("dos", False)]


def test_office_preview_ignores_xml_with_entities(caplog):
    bomb = (
        '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
        "<w:p><w:r><w:t>&a;</w:t></w:r></w:p></w:body></w:document>"
    )
    upload = f.upload("a.docx", f._zip({"word/document.xml": bomb}))
    assert storage.make_jpeg(upload, "office", extension=".docx") is None


def test_office_preview_is_not_tried_for_other_extensions():
    assert storage.make_jpeg(f.upload("a.xls", f.ole_bytes()), "office", extension=".xls") is None


def test_files_are_deleted_only_after_the_transaction_commits(django_capture_on_commit_callbacks):
    name = default_storage.save("tmp/borrar.txt", ContentFile(b"x"))
    field = type(
        "FF", (), {"storage": default_storage, "name": name, "__bool__": lambda self: True}
    )()
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        storage.delete_files_on_commit(field)
    assert default_storage.exists(name)  # aún no
    for callback in callbacks:
        callback()
    assert not default_storage.exists(name)


class FakeUser:
    email = "ana@example.com"
    is_authenticated = True


def test_log_lines_follow_the_legalys_format(caplog):
    with caplog.at_level(logging.INFO, logger="docvault"):
        logs.log_ok(
            "documents",
            "upload",
            FakeUser(),
            "documento subido correctamente",
            name="Mi pasaporte",
            size="2.4MB",
            thumbnail=True,
            nothing=None,
        )
        logs.log_rejected("documents", "upload", FakeUser(), "archivo rechazado", causa="too_large")
        logs.log_event(logging.INFO, "documents", "upload", None, "sin sesión")
    lines = [r.getMessage() for r in caplog.records]
    assert (
        lines[0]
        == 'documents :: upload :: user=ana@example.com :: documento subido correctamente :: name="Mi pasaporte" size=2.4MB thumbnail=yes'
    )
    assert (
        lines[1]
        == "documents :: upload :: user=ana@example.com :: archivo rechazado :: causa=too_large"
    )
    assert lines[2] == "documents :: upload :: user=anonymous :: sin sesión"
    assert [r.levelname for r in caplog.records] == ["INFO", "WARNING", "INFO"]


def test_human_size():
    assert logs.human_size(512) == "512B"
    assert logs.human_size(2.4 * 1024 * 1024) == "2.4MB"


def test_tests_never_use_the_real_bucket(settings):
    """Guardia: con el entorno apuntando a R2, las pruebas siguen usando el disco (una vez se llenó el bucket real)."""
    from django.core.files.storage import storages

    assert type(storages["default"]).__name__ == "FileSystemStorage"
    assert settings.USE_S3_STORAGE is False
