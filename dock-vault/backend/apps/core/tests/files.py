"""Constructores de archivos de prueba (generados en memoria; no se guarda ningún archivo real)."""

import io
import zipfile

import pillow_heif
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

pillow_heif.register_heif_opener()


def _image(fmt, size=(1200, 800), mode="RGB", color=(40, 90, 160)):
    out = io.BytesIO()
    Image.new(mode, size, color).save(out, format=fmt)
    return out.getvalue()


def png_bytes(**kw):
    return _image("PNG", **kw)


def jpeg_bytes(**kw):
    return _image("JPEG", **kw)


def heic_bytes(**kw):
    return _image("HEIF", **kw)


def pdf_bytes(pages=2):
    out = io.BytesIO()
    first = Image.new("RGB", (600, 800), "white")
    first.save(
        out, format="PDF", save_all=True, append_images=[first.copy() for _ in range(pages - 1)]
    )
    return out.getvalue()


def ooxml_bytes(kind="docx"):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/></Types>',
        )
        z.writestr(
            "_rels/.rels",
            '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>',
        )
        z.writestr("word/document.xml" if kind == "docx" else "xl/workbook.xml", "<x/>")
    return out.getvalue()


WORD_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
SHEET_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"


def _zip(parts):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        for name, content in parts.items():
            z.writestr(name, content)
    return out.getvalue()


def docx_with_text_bytes(title="Contrato de alquiler", lines=("Primera línea.", "Segunda línea.")):
    paragraphs = f'<w:p><w:pPr><w:pStyle w:val="Title"/></w:pPr><w:r><w:t>{title}</w:t></w:r></w:p>'
    paragraphs += "".join(f"<w:p><w:r><w:t>{line}</w:t></w:r></w:p>" for line in lines)
    return _zip(
        {
            "word/document.xml": f'<w:document xmlns:w="{WORD_NS}"><w:body>{paragraphs}</w:body></w:document>'
        }
    )


def xlsx_with_cells_bytes():
    sheet = (
        f'<worksheet xmlns="{SHEET_NS}"><sheetData>'
        '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row>'
        '<row r="2"><c r="A2" t="inlineStr"><is><t>Alquiler</t></is></c><c r="B2"><v>450</v></c></row>'
        "</sheetData></worksheet>"
    )
    strings = f'<sst xmlns="{SHEET_NS}"><si><t>Concepto</t></si><si><t>Monto</t></si></sst>'
    return _zip(
        {
            "xl/workbook.xml": "<workbook/>",
            "xl/sharedStrings.xml": strings,
            "xl/worksheets/sheet1.xml": sheet,
        }
    )


def ole_bytes():
    return bytes.fromhex("d0cf11e0a1b11ae1") + b"\x00" * 512


def exe_bytes():
    return b"MZ\x90\x00" + b"\x00" * 300


def plain_zip_bytes():
    out = io.BytesIO()
    zipfile.ZipFile(out, "w").writestr("a.txt", "hola")
    return out.getvalue()


def corrupt_png_bytes():
    return bytes.fromhex("89504e470d0a1a0a0000000d49484452") + b"\xff" * 64


def upload(name, data, content_type="application/octet-stream"):
    return SimpleUploadedFile(name, data, content_type=content_type)
