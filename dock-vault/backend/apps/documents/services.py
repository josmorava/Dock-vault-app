"""Operaciones sobre documentos: crear (con validación, miniaturas y etiquetas) y reemplazar el archivo."""

import uuid

from django.core.files.base import ContentFile

from apps.core import storage
from apps.core.logs import log_error

from .models import Document, Tag


def get_or_create_tags(user, names):
    """Reutiliza las etiquetas existentes del usuario (sin distinguir mayúsculas) y crea las nuevas."""
    tags = []
    for name in names:
        tag = Tag.objects.filter(owner=user, name__iexact=name).first()
        tags.append(tag or Tag.objects.create(owner=user, name=name))
    return tags


def _save_files(doc, uploaded, validated, user, saved, token=""):
    """Guarda el archivo, su miniatura y (HEIC) su vista previa, y va anotando en `saved` cada `FieldFile`
    creado (aunque la función falle a medias, así se sabe qué limpiar).
    Con `token` los nombres son únicos (reemplazos): un almacenamiento que sobrescribe (S3/R2) nunca
    pisa el archivo anterior antes de confirmar la transacción."""
    prefix = f"{token}-" if token else ""
    doc.file.save(prefix + storage.safe_filename(uploaded.name), uploaded, save=False)
    saved.append(doc.file)
    thumb = storage.make_jpeg(uploaded, validated.kind, user=user, extension=validated.extension)
    if thumb:
        doc.thumbnail.save(
            f"thumb{'-' + token if token else ''}.jpg", ContentFile(thumb), save=False
        )
        saved.append(doc.thumbnail)
    if validated.kind == "heic":
        preview = storage.make_jpeg(uploaded, "heic", storage.PREVIEW_SIZE, 85, user=user)
        if preview:
            doc.preview.save(
                f"preview{'-' + token if token else ''}.jpg", ContentFile(preview), save=False
            )
            saved.append(doc.preview)


def _save_back(doc, back, user, saved, token=""):
    """Guarda el reverso como JPEG normalizado (sin EXIF; un HEIC se convierte). `back` = (archivo, validado)."""
    uploaded, validated = back
    jpeg = storage.make_jpeg(uploaded, validated.kind, storage.BACK_SIZE, 88, user=user)
    if not jpeg:
        raise ValueError("no se pudo convertir el reverso")
    doc.back.save(f"back{'-' + token if token else ''}.jpg", ContentFile(jpeg), save=False)
    saved.append(doc.back)


def build_document(
    user, uploaded, validated, *, name, category, tags, note="", expiration_date=None, back=None
):
    """Guarda el archivo, sus miniaturas y el registro. Si algo falla, no deja archivos huérfanos."""
    doc = Document(
        id=uuid.uuid4(),
        owner=user,
        name=name,
        original_filename=(uploaded.name or "")[:255],
        file_type=validated.mime,
        file_size=validated.size,
        sha256=validated.sha256,
        category=category,
        note=note,
        expiration_date=expiration_date,
    )
    saved = []
    try:
        _save_files(doc, uploaded, validated, user, saved)
        if back:
            _save_back(doc, back, user, saved)
        doc.save()
        doc.tags.set(get_or_create_tags(user, tags))
    except Exception:
        _discard(saved)
        log_error(
            "documents",
            "upload",
            user,
            "no se pudo guardar el documento",
            causa="storage_error",
            name=name,
        )
        raise
    return doc


def _discard(saved):
    """Quita del almacenamiento lo que ESTA operación alcanzó a guardar (nunca los archivos anteriores)."""
    for field_file in saved:
        if field_file and field_file.name:
            field_file.storage.delete(field_file.name)


def replace_file(user, doc, uploaded, validated):
    """Cambia el archivo de un documento conservando nombre, categoría, etiquetas y nota.
    Los archivos anteriores se borran solo cuando la transacción se confirma."""
    old = storage.stored_targets(doc.file, doc.thumbnail, doc.preview)
    old_fields = (doc.original_filename, doc.file_type, doc.file_size, doc.sha256)
    old_back = doc.back.name if doc.back else None
    if old_back and validated.kind not in storage.PHOTO_KINDS:
        old += storage.stored_targets(
            doc.back
        )  # solo una foto lleva reverso: con un PDF o un Word se quita
        doc.back = None
    doc.thumbnail = None  # el archivo nuevo puede no tener miniatura (Word, PDF protegido)
    doc.preview = None
    saved = []
    try:
        _save_files(doc, uploaded, validated, user, saved, token=uuid.uuid4().hex[:8])
        doc.original_filename = (uploaded.name or "")[:255]
        doc.file_type, doc.file_size, doc.sha256 = validated.mime, validated.size, validated.sha256
        doc.save()
    except Exception:
        _discard(saved)
        doc.original_filename, doc.file_type, doc.file_size, doc.sha256 = old_fields
        doc.back = old_back
        log_error(
            "documents",
            "replace",
            user,
            "no se pudo reemplazar el archivo",
            causa="storage_error",
            doc_id=doc.id,
        )
        raise
    storage.delete_targets_on_commit(old)
    return doc


def set_back(user, doc, uploaded, validated):
    """Añade o cambia el reverso. El anterior se borra solo cuando la transacción se confirma."""
    old = storage.stored_targets(doc.back)
    saved = []
    try:
        _save_back(doc, (uploaded, validated), user, saved, token=uuid.uuid4().hex[:8])
        doc.save(update_fields=["back", "updated_at"])
    except Exception:
        _discard(saved)
        log_error(
            "documents",
            "back",
            user,
            "no se pudo guardar el reverso",
            causa="storage_error",
            doc_id=doc.id,
        )
        raise
    storage.delete_targets_on_commit(old)
    return doc


def remove_back(doc):
    storage.delete_files_on_commit(doc.back)
    doc.back = None
    doc.save(update_fields=["back", "updated_at"])
