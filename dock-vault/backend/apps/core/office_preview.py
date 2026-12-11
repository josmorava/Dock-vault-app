"""Miniaturas de Word (.docx) y Excel (.xlsx): una «hoja» dibujada con el principio del contenido.

Primero se intenta con LibreOffice (`libreoffice.py`, fiel y también para .doc/.xls, spec 02 R16). Si no está
instalado o falla, se usa la aproximación de aquí: un .docx/.xlsx es un zip con XML, así que se lee solo lo
necesario (los primeros párrafos o filas) y se dibuja con Pillow. Un .doc/.xls sin LibreOffice queda sin
miniatura (la interfaz muestra un icono con su extensión).

Seguridad: el XML se lee por trozos y se deja de leer en cuanto hay suficiente (un zip «bomba» nunca se
descomprime entero); si el XML trae una declaración DOCTYPE/ENTITY se descarta.
"""

import re
import zipfile
from functools import lru_cache
from xml.etree import ElementTree as ET

from PIL import Image, ImageDraw, ImageFont

from . import libreoffice
from .logs import log_rejected

PAGE = (360, 480)  # proporción de una hoja vertical
MARGIN = 26
CHUNK = 64 * 1024
MAX_XML_BYTES = (
    8 * 1024 * 1024
)  # lo máximo que se descomprime de una parte, aunque no se haya completado
MAX_PARAGRAPHS = 40
MAX_ROWS, MAX_COLS = 13, 4
INK = (45, 48, 52)
SOFT = (200, 203, 207)

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def _events(zf: zipfile.ZipFile, part: str, wanted):
    """Recorre los elementos `wanted` (nombres con espacio de nombres) de una parte del zip, leyendo por trozos.
    Es un generador: quien lo consume deja de pedir cuando ya tiene suficiente."""
    parser = ET.XMLPullParser(["end"])
    read = 0
    with zf.open(part) as handle:
        while read < MAX_XML_BYTES:
            chunk = handle.read(CHUNK)
            if not chunk:
                break
            if read == 0 and (b"<!DOCTYPE" in chunk or b"<!ENTITY" in chunk):
                return
            read += len(chunk)
            parser.feed(chunk)
            for _event, element in parser.read_events():
                if element.tag in wanted:
                    yield element
                    element.clear()


def _text(element, tag) -> str:
    return "".join(node.text or "" for node in element.iter(tag))


def read_docx(zf: zipfile.ZipFile) -> list[tuple[str, bool]]:
    """Los primeros párrafos con texto: [(texto, es_título)]."""
    paragraphs = []
    for paragraph in _events(zf, "word/document.xml", {W + "p"}):
        text = " ".join(_text(paragraph, W + "t").split())
        if not text:
            continue
        style = paragraph.find(f"{W}pPr/{W}pStyle")
        style_id = (style.get(W + "val") if style is not None else "") or ""
        is_title = bool(re.match(r"(?i)(title|heading|t[ií]tulo|ttulo)", style_id))
        paragraphs.append((text, is_title))
        if len(paragraphs) >= MAX_PARAGRAPHS:
            break
    return paragraphs


def _column(reference: str) -> int:
    letters = re.match(r"[A-Za-z]+", reference or "")
    number = 0
    for char in letters.group(0).upper() if letters else "A":
        number = number * 26 + ord(char) - 64
    return number - 1


def read_xlsx(zf: zipfile.ZipFile) -> list[list[str]]:
    """Las primeras filas de la primera hoja, como texto."""
    names = zf.namelist()
    sheets = sorted(n for n in names if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n))
    if not sheets:
        return []
    shared = []
    if "xl/sharedStrings.xml" in names:
        for item in _events(zf, "xl/sharedStrings.xml", {S + "si"}):
            shared.append(" ".join(_text(item, S + "t").split()))
            if len(shared) >= 2000:
                break
    rows = []
    for row in _events(zf, sheets[0], {S + "row"}):
        cells = {}
        for cell in row.findall(S + "c"):
            kind = cell.get("t")
            if kind == "s":
                index = (cell.findtext(S + "v") or "").strip()
                value = shared[int(index)] if index.isdigit() and int(index) < len(shared) else ""
            elif kind == "inlineStr":
                value = " ".join(_text(cell, S + "t").split())
            else:
                value = (cell.findtext(S + "v") or "").strip()
            column = _column(cell.get("r", ""))
            if value and column < MAX_COLS:
                cells[column] = value
        if cells:
            rows.append([cells.get(i, "") for i in range(MAX_COLS)])
        if len(rows) >= MAX_ROWS:
            break
    return rows


FONT_DIRS = (
    "/usr/share/fonts/truetype/dejavu/",
)  # paquete fonts-dejavu-core (ver backend/Dockerfile)


@lru_cache(maxsize=8)
def _font(size: int, bold: bool = False):
    """DejaVu Sans (trae tildes y ñ); si no está instalada, la letra por defecto de Pillow (solo ASCII)."""
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    for folder in FONT_DIRS:
        try:
            return ImageFont.truetype(folder + name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def _wrap(draw, text: str, font, width: int) -> list[str]:
    lines, current = [], ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=font) <= width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def _fit(draw, text: str, font, width: int) -> str:
    if draw.textlength(text, font=font) <= width:
        return text
    while text and draw.textlength(text + "…", font=font) > width:
        text = text[:-1]
    return text + "…"


def draw_document(paragraphs) -> Image.Image:
    page = Image.new("RGB", PAGE, "white")
    draw = ImageDraw.Draw(page)
    width = PAGE[0] - 2 * MARGIN
    y = MARGIN
    for text, is_title in paragraphs:
        font = _font(16, True) if is_title else _font(10)
        step = 22 if is_title else 14
        for line in _wrap(draw, text, font, width):
            if y + step > PAGE[1] - MARGIN:
                return page
            draw.text((MARGIN, y), line, fill=(20, 22, 26) if is_title else INK, font=font)
            y += step
        y += 4 if is_title else 7
    return page


def draw_sheet(rows) -> Image.Image:
    page = Image.new("RGB", PAGE, "white")
    draw = ImageDraw.Draw(page)
    font = _font(10)
    pad = 10
    columns = max(
        1, max((max((i for i, v in enumerate(r) if v), default=0) for r in rows), default=0) + 1
    )
    columns = min(columns, MAX_COLS)
    cell_w = (PAGE[0] - 2 * pad) // columns
    cell_h = 26
    for r, row in enumerate(rows):
        top = pad + r * cell_h
        if top + cell_h > PAGE[1] - pad:
            break
        for c in range(columns):
            left = pad + c * cell_w
            fill = (232, 236, 240) if r == 0 else "white"
            draw.rectangle((left, top, left + cell_w, top + cell_h), fill=fill, outline=SOFT)
            draw.text(
                (left + 5, top + 6), _fit(draw, row[c], font, cell_w - 10), fill=INK, font=font
            )
    return page


def render(uploaded, extension: str, max_side: int = 640) -> Image.Image | None:
    """Imagen de la primera página de un Word/Excel. Primero con LibreOffice (fiel, también .doc/.xls); si no
    está o falla, la «hoja» dibujada aquí con el principio del .docx/.xlsx. None si no hay nada que mostrar."""
    if extension in (".doc", ".docx", ".xls", ".xlsx") and libreoffice.available():
        try:
            image = libreoffice.render(uploaded, extension, max_side)
        except Exception:  # tiempo agotado o archivo que LibreOffice no abre: queda la aproximación
            log_rejected(
                "core", "thumbnail", None, "LibreOffice no pudo convertirlo", causa="libreoffice"
            )
            image = None
        if image is not None:
            return image
    if extension not in (".docx", ".xlsx"):
        return None
    uploaded.seek(0)
    try:
        with zipfile.ZipFile(uploaded) as zf:
            if extension == ".docx":
                paragraphs = read_docx(zf)
                return draw_document(paragraphs) if paragraphs else None
            rows = read_xlsx(zf)
            return draw_sheet(rows) if rows else None
    finally:
        uploaded.seek(0)
