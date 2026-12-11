"""Exportar todo lo de una cuenta en un .zip, generado en streaming (los bytes salen mientras se arma: no usa memoria
proporcional al tamaño ni choca con el límite de tiempo de una respuesta inactiva).

Contenido: `documentos/<categoría>/…` (los originales, con su nombre), `notas/*.md`, `datos.json` (metadatos, categorías
y etiquetas) y `LEEME.txt`.
"""

import io
import json
import re
import zipfile
from datetime import datetime

from django.utils import timezone, translation
from django.utils.translation import gettext as _

from apps.core.logs import log_error
from apps.documents.models import Category, Document, Tag
from apps.documents.views import download_filename
from apps.notes.models import Note


class _Sink(io.RawIOBase):
    """Destino «sin retroceso» para `zipfile`: acumula lo escrito y lo entrega a cada `drain()`."""

    def __init__(self):
        self._chunks: list[bytes] = []
        self._pos = 0

    def writable(self):
        return True

    def write(self, data):
        self._chunks.append(bytes(data))
        self._pos += len(data)
        return len(data)

    def tell(self):
        return self._pos

    def drain(self) -> bytes:
        data, self._chunks = b"".join(self._chunks), []
        return data


def clean(name: str, fallback: str = "item") -> str:
    """Un nombre válido para una carpeta o archivo del zip (sin rutas ni caracteres de control)."""
    name = re.sub(r'[\x00-\x1f\x7f/\\:*?"<>|]', "_", name or "").strip(" .")
    return name[:120] or fallback


class _Names:
    """Evita nombres repetidos dentro de una carpeta: «a.pdf», «a (2).pdf»."""

    def __init__(self):
        self._used: set[str] = set()

    def unique(self, path: str) -> str:
        candidate, n = path, 1
        stem, dot, ext = path.rpartition(".")
        if not dot or "/" in ext:
            stem, ext = path, ""
        while candidate.lower() in self._used:
            n += 1
            candidate = f"{stem} ({n}){'.' + ext if ext else ''}"
        self._used.add(candidate.lower())
        return candidate


def filename_stamp(now: datetime | None = None) -> str:
    return f"docvault-{timezone.localtime(now or timezone.now()):%Y-%m-%d}.zip"


def _readme(user) -> str:
    with translation.override(user.language):
        return "\n".join(
            [
                _("DocVault · copy of your data"),
                "",
                _("Generated on %(date)s for %(email)s.")
                % {"date": f"{timezone.localtime():%Y-%m-%d %H:%M}", "email": user.email},
                "",
                _("documents/   your files, in one folder per category."),
                _("notes/       one Markdown file per note."),
                _("data.json    names, categories, tags, notes and dates of everything."),
                "",
                _("Items in the trash are not included."),
            ]
        )


def _note_markdown(note: Note) -> str:
    lines = [f"# {note.title}", ""]
    if note.due_date:
        lines.append(f"- due: {note.due_date.isoformat()}")
    if note.remind_at:
        lines.append(
            f"- remind: {timezone.localtime(note.remind_at).isoformat(timespec='minutes')}"
        )
    if lines[-1] != "":
        lines.append("")
    lines.append(note.content)
    return "\n".join(lines) + "\n"


def stream(user):
    """Generador de bytes del .zip de `user`."""
    sink = _Sink()
    archive = zipfile.ZipFile(sink, "w", compression=zipfile.ZIP_DEFLATED)
    docs = list(
        Document.objects.filter(owner=user).select_related("category").prefetch_related("tags")
    )
    notes = list(Note.objects.filter(owner=user))
    names, missing, files = _Names(), [], []
    now = timezone.localtime().timetuple()[:6]

    def info(path):
        entry = zipfile.ZipInfo(path, date_time=now)
        entry.compress_type = zipfile.ZIP_DEFLATED
        return entry

    for doc in docs:
        folder = clean(doc.category.display_name, "category")
        path = names.unique(f"documents/{folder}/{clean(download_filename(doc), 'file')}")
        try:
            with (
                doc.file.open("rb") as source,
                archive.open(info(path), "w", force_zip64=True) as dest,
            ):
                for chunk in iter(lambda: source.read(1024 * 1024), b""):
                    dest.write(chunk)
                    if data := sink.drain():
                        yield data
        except Exception:
            log_error("users", "export", user, "no se pudo leer un archivo", doc_id=doc.id)
            missing.append(str(doc.id))
            continue
        entry = {"id": str(doc.id), "file": path}
        if doc.back:
            back_path = names.unique(path.rsplit(".", 1)[0] + "__back.jpg")
            try:
                with doc.back.open("rb") as source:
                    archive.writestr(info(back_path), source.read())
                entry["back"] = back_path
            except Exception:
                missing.append(f"{doc.id}:back")
        files.append(entry)
        if data := sink.drain():
            yield data

    note_names = _Names()
    for note in notes:
        archive.writestr(
            info(note_names.unique(f"notes/{clean(note.title, 'note')}.md")), _note_markdown(note)
        )
    if data := sink.drain():
        yield data

    by_id = {item["id"]: item for item in files}
    payload = {
        "exported_at": timezone.now().isoformat(),
        "account": {"name": user.name, "email": user.email, "language": user.language},
        "categories": [
            {"name": c.display_name, "color": c.color} for c in Category.objects.filter(owner=user)
        ],
        "tags": [t.name for t in Tag.objects.filter(owner=user)],
        "documents": [
            {
                "name": d.name,
                "file": by_id.get(str(d.id), {}).get("file"),
                "back": by_id.get(str(d.id), {}).get("back"),
                "category": d.category.display_name,
                "tags": [t.name for t in d.tags.all()],
                "note": d.note,
                "type": d.file_type,
                "size": d.file_size,
                "sha256": d.sha256,
                "expiration_date": d.expiration_date.isoformat() if d.expiration_date else None,
                "favorite": d.is_favorite,
                "created_at": d.created_at.isoformat(),
            }
            for d in docs
        ],
        "notes": [
            {
                "title": n.title,
                "content": n.content,
                "due_date": n.due_date.isoformat() if n.due_date else None,
                "remind_at": n.remind_at.isoformat() if n.remind_at else None,
                "created_at": n.created_at.isoformat(),
            }
            for n in notes
        ],
        "missing_files": missing,
    }
    archive.writestr(info("data.json"), json.dumps(payload, ensure_ascii=False, indent=2))
    archive.writestr(info("README.txt"), _readme(user))
    archive.close()
    if data := sink.drain():
        yield data
