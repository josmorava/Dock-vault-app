"""Miniatura fiel de Word y Excel (.docx, .xlsx, .doc, .xls) con LibreOffice (spec 02 R16).

LibreOffice convierte SOLO la primera página u hoja a PDF y esa página se dibuja con pypdfium2, como las de un
PDF. Cada conversión usa un perfil nuevo y temporal donde las macros están desactivadas del todo y los enlaces
externos (imágenes o datos de internet) no se actualizan nunca: el archivo de la persona no ejecuta nada ni
descarga nada. Si tarda más de `TIMEOUT` segundos se corta (con todos sus procesos). Si LibreOffice no está
instalado o falla, `render` devuelve None y `office_preview` dibuja la aproximación de siempre.
"""

import json
import os
import shutil
import signal
import subprocess
import tempfile
from pathlib import Path

import pypdfium2 as pdfium
from django.conf import settings
from PIL import Image, ImageChops

TIMEOUT = 60
# Filtro de entrada fijo por extensión: así un archivo que LibreOffice no entiende falla en vez de abrirse como
# texto plano (y dibujar sus bytes como una «página» de símbolos).
IMPORT_FILTER = {
    ".doc": ("MS Word 97", "writer_pdf_Export"),
    ".docx": ("MS Word 2007 XML", "writer_pdf_Export"),
    ".xls": ("MS Excel 97", "calc_pdf_Export"),
    ".xlsx": ("Calc MS Excel 2007 XML", "calc_pdf_Export"),
}

# Perfil de LibreOffice: macros en «muy alta» (no se ejecuta ninguna) y enlaces externos «nunca»
PROFILE = """<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema"
           xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
 <item oor:path="/org.openoffice.Office.Common/Security/Scripting"><prop oor:name="MacroSecurityLevel" oor:op="fuse"><value>3</value></prop></item>
 <item oor:path="/org.openoffice.Office.Common/Security/Scripting"><prop oor:name="DisableMacrosExecution" oor:op="fuse"><value>true</value></prop></item>
 <item oor:path="/org.openoffice.Office.Common/Security/Scripting"><prop oor:name="BlockUntrustedRefererLinks" oor:op="fuse"><value>true</value></prop></item>
 <item oor:path="/org.openoffice.Office.Writer/Content/Update"><prop oor:name="Link" oor:op="fuse"><value>2</value></prop></item>
 <item oor:path="/org.openoffice.Office.Calc/Content/Update"><prop oor:name="Link" oor:op="fuse"><value>2</value></prop></item>
</oor:items>
"""


def available() -> bool:
    return bool(
        getattr(settings, "OFFICE_THUMBNAILS_WITH_LIBREOFFICE", True) and shutil.which("soffice")
    )


def _convert(source: Path, workdir: Path, extension: str) -> Path | None:
    profile = workdir / "profile"
    (profile / "user").mkdir(parents=True)
    (profile / "user" / "registrymodifications.xcu").write_text(PROFILE, encoding="utf-8")
    options = {"PageRange": {"type": "string", "value": "1"}}
    import_filter, export_filter = IMPORT_FILTER[extension]
    export = f"pdf:{export_filter}:{json.dumps(options)}"
    command = [
        shutil.which("soffice"), f"-env:UserInstallation={profile.as_uri()}",
        "--headless", "--norestore", "--nologo", "--nodefault", "--nolockcheck",
        f"--infilter={import_filter}", "--convert-to", export, "--outdir", str(workdir), str(source),
    ]  # fmt: skip
    env = {"PATH": os.environ.get("PATH", ""), "HOME": str(workdir), "LANG": "C.UTF-8"}
    process = subprocess.Popen(
        command,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=env,
        start_new_session=True,
    )
    try:
        process.wait(timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)  # LibreOffice lanza varios procesos: se cortan todos
        process.wait()
        raise
    pdf = workdir / f"{source.stem}.pdf"
    return pdf if pdf.exists() else None


def _is_blank(image: Image.Image) -> bool:
    gray = image.convert("L")
    return ImageChops.invert(gray).getbbox() is None


def render(uploaded, extension: str, max_side: int) -> Image.Image | None:
    """La primera página tal como se ve en Word/Excel, o None (sin LibreOffice, fallo, tiempo agotado o en blanco)."""
    with tempfile.TemporaryDirectory(prefix="docvault-office-") as tmp:
        workdir = Path(tmp)
        source = workdir / f"documento{extension}"
        uploaded.seek(0)
        with source.open("wb") as out:
            shutil.copyfileobj(uploaded, out)
        uploaded.seek(0)
        pdf_path = _convert(source, workdir, extension)
        if pdf_path is None:
            return None
        pdf = pdfium.PdfDocument(str(pdf_path))
        try:
            page = pdf[0]
            width, height = page.get_size()
            image = page.render(scale=min(max_side / max(width, height), 4)).to_pil()
        finally:
            pdf.close()
    return None if _is_blank(image) else image
