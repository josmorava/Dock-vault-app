"""Validación de los formularios de documentos (Marshmallow) y serialización para el frontend."""

import re

from django.utils.translation import gettext_noop
from marshmallow import ValidationError, fields, pre_load, validate

from apps.core.collation import spanish_order
from apps.core.dates import expiry_status
from apps.core.schemas import REQUIRED, BaseSchema, text

from .categories import DEFAULT_CATEGORIES, STICKER_COLORS
from .models import Category, Tag

MAX_TAGS = 10
MAX_TAG_LENGTH = 50


class DocumentSchema(BaseSchema):
    """Campos editables de un documento (la subida añade el archivo aparte)."""

    name = text(required=True, validate=validate.Length(min=1, max=255, error=REQUIRED))

    @pre_load
    def strip_name(self, data, **kwargs):
        """«   » no es un nombre: se recorta antes de validar para que cuente como vacío."""
        if isinstance(data.get("name"), str):
            data = {**data, "name": data["name"].strip()}
        return data

    category = fields.UUID(
        required=True,
        error_messages={
            "required": REQUIRED,
            "null": REQUIRED,
            "invalid": gettext_noop("Choose a valid category."),
        },
    )
    tags = fields.List(
        fields.Str(),
        load_default=list,
        validate=validate.Length(max=MAX_TAGS, error=gettext_noop("Use at most 10 tags.")),
    )
    note = fields.Str(
        load_default="",
        validate=validate.Length(max=5000, error=gettext_noop("The note is too long.")),
    )
    expiration_date = fields.Date(
        load_default=None,
        allow_none=True,
        error_messages={"invalid": gettext_noop("Enter a valid date.")},
    )


class CategorySchema(BaseSchema):
    """Categoría propia: nombre y uno de los colores pastel de los stickers."""

    name = text(required=True, validate=validate.Length(min=1, max=80, error=REQUIRED))
    color = fields.Str(
        load_default=STICKER_COLORS[-1],
        validate=validate.OneOf(STICKER_COLORS, error=gettext_noop("Choose one of the colors.")),
    )

    @pre_load
    def tidy_name(self, data, **kwargs):
        if isinstance(data.get("name"), str):
            data = {**data, "name": " ".join(data["name"].split())}
        return data


class TagSchema(BaseSchema):
    """Renombrar una etiqueta: 1-50 caracteres, con los espacios normalizados."""

    name = text(
        required=True,
        validate=validate.Length(
            min=1, max=MAX_TAG_LENGTH, error=gettext_noop("A tag can have at most 50 characters.")
        ),
    )

    @pre_load
    def tidy_name(self, data, **kwargs):
        if isinstance(data.get("name"), str):
            data = {**data, "name": " ".join(data["name"].split())}
        return data


def form_list(post, key):
    """Lee una lista de un FormData: acepta `tags` repetido y el formato `tags[0]`, `tags[1]` de Inertia."""
    values = list(post.getlist(key))
    indexed = sorted(
        (
            (int(m.group(1)), v)
            for k in post
            if (m := re.fullmatch(rf"{re.escape(key)}\[(\d+)\]", k))
            for v in post.getlist(k)
        ),
    )
    return values + [v for _i, v in indexed]


def clean_form(post):
    """FormData → dict listo para el esquema (lista de etiquetas, fecha vacía = None)."""
    data = {key: post.get(key, "") for key in ("name", "category", "note", "expiration_date")}
    data["tags"] = form_list(post, "tags")
    if not data["expiration_date"]:
        data["expiration_date"] = None
    return data


def clean_json(body):
    """Cuerpo JSON de la edición → dict para el esquema (fecha vacía = sin vencimiento)."""
    data = {
        k: body[k] for k in ("name", "category", "tags", "note", "expiration_date") if k in body
    }
    if data.get("expiration_date") in ("", None):
        data["expiration_date"] = None
    for key in ("note", "tags"):
        if data.get(key) is None:
            data.pop(key, None)
    return data


def normalize_tag_names(names):
    """Quita espacios, descarta vacías y repetidas (sin distinguir mayúsculas) y valida el largo."""
    seen, clean = set(), []
    for raw in names:
        name = " ".join(str(raw).split())
        if not name:
            continue
        if len(name) > MAX_TAG_LENGTH:
            raise ValidationError(gettext_noop("A tag can have at most 50 characters."), "tags")
        if name.lower() not in seen:
            seen.add(name.lower())
            clean.append(name)
    return clean


def user_category(user, category_id):
    """La categoría debe ser del propio usuario."""
    return Category.objects.filter(owner=user, pk=category_id).first()


_BASE_ORDER = {code: position for position, (code, _name, _color) in enumerate(DEFAULT_CATEGORIES)}


def ordered_categories(categories):
    """Las que vienen de las 8 base en su orden de siempre (Identidad … Otros, aunque se hayan renombrado) y después
    las propias por nombre."""
    return sorted(
        categories,
        key=lambda c: (
            (0, _BASE_ORDER[c.code], "") if c.code in _BASE_ORDER else (1, 0, c.name.lower())
        ),
    )


def category_options(user):
    """Categorías que puede usar el usuario, para los selectores y filtros."""
    return [
        {"id": str(c.id), "name": c.display_name, "color": c.color, "locked": c.is_locked}
        for c in ordered_categories(Category.objects.filter(owner=user))
    ]


def pinned_shortcuts(user):
    """Categorías y etiquetas que la persona fijó como atajos del menú lateral (categorías primero)."""
    categories = Category.objects.filter(owner=user, is_pinned=True)
    tags = Tag.objects.filter(owner=user, is_pinned=True).order_by(spanish_order("name"))
    return [
        {"kind": "category", "id": str(c.id), "name": c.display_name, "color": c.color}
        for c in ordered_categories(categories)
    ] + [{"kind": "tag", "id": str(t.id), "name": t.name, "color": ""} for t in tags]


_HEIC = {"image/heic", "image/heif"}


def preview_kind(doc):
    """Qué se puede mostrar en línea: 'image', 'pdf' o None (Word/Excel y .doc/.xls: solo descarga).
    Un HEIC se muestra con su `preview` JPEG, porque los navegadores no leen HEIC."""
    if doc.file_type in ("image/jpeg", "image/png"):
        return "image"
    if doc.file_type in _HEIC:
        return "image" if doc.preview else None
    return "pdf" if doc.file_type == "application/pdf" else None


def extension_of(doc):
    """La extensión del archivo original en mayúsculas («PDF»), o vacío si no tiene."""
    name = doc.original_filename
    return name.rsplit(".", 1)[-1].upper() if "." in name else ""


def serialize_document(doc):
    return {
        "id": str(doc.id),
        "name": doc.name,
        "original_filename": doc.original_filename,
        "extension": extension_of(doc),
        "file_type": doc.file_type,
        "file_size": doc.file_size,
        "category": {
            "id": str(doc.category_id),
            "name": doc.category.display_name,
            "color": doc.category.color,
        },
        "tags": [{"id": str(tag.id), "name": tag.name} for tag in doc.tags.all()],
        "note": doc.note,
        "expiration_date": doc.expiration_date.isoformat() if doc.expiration_date else None,
        "expiry_status": expiry_status(doc.expiration_date),
        "is_favorite": doc.is_favorite,
        "has_thumbnail": bool(doc.thumbnail),
        "has_back": bool(doc.back),
        "created_at": doc.created_at.isoformat(),
    }


def serialize_detail(doc):
    """Lo de la tarjeta más lo que solo muestra la página de detalle."""
    return {
        **serialize_document(doc),
        "sha256": doc.sha256,
        "preview": preview_kind(doc),
        # solo una foto puede llevar reverso
        "can_have_back": doc.file_type in ("image/jpeg", "image/png", *_HEIC),
        "updated_at": doc.updated_at.isoformat(),
    }
