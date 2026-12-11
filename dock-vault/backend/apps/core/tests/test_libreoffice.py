"""Miniaturas fieles de Word y Excel con LibreOffice (spec 02 R16).

Hacen la conversión de verdad (unos segundos cada una): solo corren donde LibreOffice está instalado (el
contenedor del backend). En la CI de GitHub, sin LibreOffice, se saltan y queda la aproximación con Pillow.
"""

import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from apps.core import libreoffice, office_preview, storage
from apps.core.tests import files as f

pytestmark = pytest.mark.skipif(
    shutil.which("soffice") is None, reason="LibreOffice no está instalado"
)


@pytest.fixture(autouse=True)
def with_libreoffice(settings):
    settings.OFFICE_THUMBNAILS_WITH_LIBREOFFICE = True


def office_bytes(name):
    """Un Word o Excel real (como los que sube la gente), creado con el propio LibreOffice desde texto o CSV."""
    target = Path(name).suffix[1:]
    source, convert = (
        ("t.txt", {"doc": "doc:MS Word 97"})
        if target in ("doc", "docx")
        else ("t.csv", {"xls": "xls:MS Excel 97"})
    )
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / source).write_text(
            "Documento de prueba\n" if source == "t.txt" else "Nombre,Total\nAna,12\n"
        )
        subprocess.run(
            ["soffice", f"-env:UserInstallation=file://{tmp}/p", "--headless",
             "--convert-to", convert.get(target, target), "--outdir", tmp, str(Path(tmp) / source)],
            check=True, capture_output=True, timeout=120,
        )  # fmt: skip
        return (Path(tmp) / f"t.{target}").read_bytes()


@pytest.mark.parametrize("name", ["a.docx", "a.xlsx", "a.doc", "a.xls"])
def test_word_and_excel_get_a_faithful_thumbnail(name):
    extension = Path(name).suffix
    jpeg = storage.make_jpeg(f.upload(name, office_bytes(name)), "office", extension=extension)
    assert jpeg and jpeg[:3] == b"\xff\xd8\xff"


def test_a_blank_document_keeps_the_icon():
    assert (
        storage.make_jpeg(f.upload("a.docx", f.ooxml_bytes()), "office", extension=".docx") is None
    )


def test_a_file_libreoffice_cannot_open_has_no_thumbnail():
    # Con el filtro de entrada fijo no se abre como texto plano (antes dibujaba sus bytes como una página)
    assert storage.make_jpeg(f.upload("a.doc", f.ole_bytes()), "office", extension=".doc") is None


def test_when_libreoffice_takes_too_long_the_drawn_preview_is_used(monkeypatch, caplog):
    monkeypatch.setattr(libreoffice, "TIMEOUT", 0.01)
    image = office_preview.render(f.upload("a.docx", office_bytes("a.docx")), ".docx")
    assert image is not None and image.size == office_preview.PAGE  # la «hoja» dibujada
    assert "causa=libreoffice" in caplog.text


def test_each_extension_has_a_fixed_import_filter():
    assert set(libreoffice.IMPORT_FILTER) == {".doc", ".docx", ".xls", ".xlsx"}


def test_the_profile_blocks_macros_and_external_links():
    assert (
        '<prop oor:name="MacroSecurityLevel" oor:op="fuse"><value>3</value>' in libreoffice.PROFILE
    )
    assert (
        '<prop oor:name="DisableMacrosExecution" oor:op="fuse"><value>true</value>'
        in libreoffice.PROFILE
    )
    assert libreoffice.PROFILE.count('<prop oor:name="Link" oor:op="fuse"><value>2</value>') == 2
