"""Validación de archivos subidos, huella sha256 y miniaturas.

Reglas (ver .docs/02-TRD.md §5 y la spec 02 §6): tamaño ≤ MAX_UPLOAD_SIZE_MB, extensión permitida y
**contenido real** coincidente (magic bytes con libmagic). Las miniaturas se generan de forma síncrona.
"""

import hashlib
import io
import os
import zipfile
from dataclasses import dataclass

import magic
import pillow_heif
import pypdfium2 as pdfium
from django.conf import settings
from django.core.exceptions import SuspiciousFileOperation
from django.db import transaction
from django.utils.text import get_valid_filename
from django.utils.translation import gettext as _
from PIL import Image, ImageOps, UnidentifiedImageError

from . import office_preview
from .logs import log_error

pillow_heif.register_heif_opener()
Image.MAX_IMAGE_PIXELS = 60_000_000  # protección contra «bombas de descompresión»

DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
OLE = "application/x-ole-storage"  # contenedor OLE genérico: no distingue Word de Excel

# extensión → (tipos MIME válidos, clase de archivo)
ALLOWED = {
    ".jpg": ({"image/jpeg"}, "image"),
    ".jpeg": ({"image/jpeg"}, "image"),
    ".png": ({"image/png"}, "image"),
    ".heic": ({"image/heic", "image/heif"}, "heic"),
    ".pdf": ({"application/pdf"}, "pdf"),
    ".docx": ({DOCX}, "office"),
    ".xlsx": ({XLSX}, "office"),
    ".doc": ({OLE, "application/msword"}, "office"),
    ".xls": ({OLE, "application/vnd.ms-excel"}, "office"),
}
ZIP_LIKE = {"application/zip", "application/x-zip-compressed", "application/octet-stream"}
THUMBNAIL_SIZE = 480
PREVIEW_SIZE = 1600
BACK_SIZE = (
    2400  # el reverso se guarda como JPEG de hasta 2400 px (se lee bien a pantalla completa)
)
PHOTO_KINDS = {"image", "heic"}  # lo único que puede tener reverso, y lo único que puede serlo
HEAD_BYTES = 256 * 1024
INLINE_KINDS = {"image", "heic", "pdf"}  # lo que se puede mostrar en línea; el resto, solo descarga


class UploadError(Exception):
    """Archivo rechazado. `code` es estable (para logs y pruebas); `message` va traducido al usuario."""

    def __init__(self, code, message, **detail):
        super().__init__(message)
        self.code = code
        self.message = message
        self.detail = detail


@dataclass
class ValidatedUpload:
    extension: str
    mime: str
    kind: str  # image | heic | pdf | office
    size: int
    sha256: str


def safe_filename(name: str) -> str:
    """Nombre seguro para la clave del almacenamiento (sin rutas, sin caracteres raros, ≤ 100)."""
    try:
        base = get_valid_filename(os.path.basename(name or ""))
    except SuspiciousFileOperation:  # vacío, «.» o «..»
        base = "file"
    stem, ext = os.path.splitext(base)
    return f"{stem[: 100 - len(ext)]}{ext}"


def _looks_like_ooxml(uploaded, extension: str) -> bool:
    """Respaldo cuando libmagic dice «zip»: un .docx/.xlsx real trae [Content_Types].xml y su carpeta."""
    uploaded.seek(0)
    try:
        names = zipfile.ZipFile(uploaded).namelist()
    except zipfile.BadZipFile:
        return False
    finally:
        uploaded.seek(0)
    folder = "word/" if extension == ".docx" else "xl/"
    return "[Content_Types].xml" in names and any(n.startswith(folder) for n in names)


def _sha256(uploaded) -> str:
    digest = hashlib.sha256()
    uploaded.seek(0)
    for chunk in iter(lambda: uploaded.read(1024 * 1024), b""):
        digest.update(chunk)
    uploaded.seek(0)
    return digest.hexdigest()


def validate_upload(uploaded, max_mb=None) -> ValidatedUpload:
    """Comprueba tamaño, extensión y contenido real; devuelve los datos del archivo o lanza UploadError."""
    max_mb = max_mb or settings.MAX_UPLOAD_SIZE_MB
    size = uploaded.size
    if size == 0:
        raise UploadError("empty_file", _("The file is empty."))
    if size > max_mb * 1024 * 1024:
        raise UploadError(
            "too_large",
            _("The file is too large (maximum %(max)s MB).") % {"max": max_mb},
            size=size,
        )

    extension = os.path.splitext(uploaded.name or "")[1].lower()
    if extension not in ALLOWED:
        allowed = ", ".join(sorted(ALLOWED))
        raise UploadError(
            "bad_extension",
            _("File type not allowed. Allowed types: %(types)s.") % {"types": allowed},
            ext=extension or "(none)",
        )

    valid_mimes, kind = ALLOWED[extension]
    uploaded.seek(0)
    mime = magic.from_buffer(uploaded.read(HEAD_BYTES), mime=True)
    uploaded.seek(0)
    ok = mime in valid_mimes or (
        extension in (".docx", ".xlsx")
        and mime in ZIP_LIKE
        and _looks_like_ooxml(uploaded, extension)
    )
    if not ok:
        raise UploadError(
            "content_mismatch",
            _("The file content does not match its extension."),
            ext=extension,
            detected=mime,
        )
    if mime in ZIP_LIKE:  # .docx/.xlsx confirmados por su estructura interna
        mime = DOCX if extension == ".docx" else XLSX

    if kind in ("image", "heic"):
        try:
            with Image.open(uploaded) as image:
                image.verify()
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError, SyntaxError) as exc:
            raise UploadError(
                "corrupt_image",
                _("The image is damaged or not supported."),
                ext=extension,
                error=type(exc).__name__,
            ) from exc
        finally:
            uploaded.seek(0)

    return ValidatedUpload(
        extension=extension, mime=mime, kind=kind, size=size, sha256=_sha256(uploaded)
    )


def _jpeg_bytes(image: Image.Image, max_side: int, quality: int) -> bytes:
    image = ImageOps.exif_transpose(image)
    if image.mode in ("RGBA", "LA", "P"):
        image = image.convert("RGBA")
        background = Image.new("RGB", image.size, "white")
        background.paste(image, mask=image.split()[-1])
        image = background
    else:
        image = image.convert("RGB")
    image.thumbnail((max_side, max_side), Image.LANCZOS)
    out = io.BytesIO()
    image.save(out, "JPEG", quality=quality, optimize=True)
    return out.getvalue()


def make_jpeg(
    uploaded,
    kind: str,
    max_side: int = THUMBNAIL_SIZE,
    quality: int = 82,
    user=None,
    extension: str = "",
):
    """JPEG reducido de una imagen, HEIC, la primera página de un PDF o el principio de un .docx/.xlsx
    (`extension` solo hace falta para estos últimos). None si no se puede (no es error)."""
    try:
        uploaded.seek(0)
        if kind in ("image", "heic"):
            with Image.open(uploaded) as image:
                return _jpeg_bytes(image, max_side, quality)
        if kind == "office":
            page = office_preview.render(uploaded, extension, max_side)
            return _jpeg_bytes(page, max_side, quality) if page else None
        if kind == "pdf":
            pdf = pdfium.PdfDocument(uploaded.read())
            page = pdf[0]
            width, height = page.get_size()
            scale = min(max_side / max(width, height), 4)
            return _jpeg_bytes(page.render(scale=scale).to_pil(), max_side, quality)
    except Exception:  # PDF protegido o dañado, imagen rara…: el documento se guarda sin miniatura
        log_error("core", "thumbnail", user, "no se pudo generar la miniatura", kind=kind)
    finally:
        uploaded.seek(0)
    return None


def stored_targets(*field_files) -> list:
    """(almacenamiento, nombre) de cada archivo guardado. Hay que tomarlo ANTES de reemplazar el archivo,
    porque un `FieldFile` cambia de nombre al guardar otro."""
    return [(f.storage, f.name) for f in field_files if f and f.name]


def delete_targets_on_commit(targets) -> None:
    """Borra archivos del almacenamiento solo cuando la transacción se confirma (ATOMIC_REQUESTS):
    si la petición falla y se revierte, el archivo antiguo sigue ahí."""
    targets = list(targets)

    def _delete():
        for storage, name in targets:
            try:
                storage.delete(name)
            except Exception:
                log_error("core", "storage-delete", None, "no se pudo borrar el archivo", name=name)

    transaction.on_commit(_delete)


def delete_files_on_commit(*field_files) -> None:
    delete_targets_on_commit(stored_targets(*field_files))
