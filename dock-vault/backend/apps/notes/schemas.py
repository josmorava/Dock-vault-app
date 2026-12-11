"""Validación de los formularios de notas (Marshmallow)."""

from django.utils.translation import gettext_noop
from marshmallow import fields, pre_load, validate

from apps.core.schemas import REQUIRED, BaseSchema, text

MAX_TITLE = 255
MAX_CONTENT = 20_000


class NoteSchema(BaseSchema):
    """Título obligatorio (sin espacios sobrantes), contenido opcional y, si se quiere, vencimiento y recordatorio."""

    title = text(
        required=True,
        validate=[
            validate.Length(min=1, error=REQUIRED),
            validate.Length(max=MAX_TITLE, error=gettext_noop("The title is too long.")),
        ],
    )
    content = fields.Str(
        load_default="",
        validate=validate.Length(max=MAX_CONTENT, error=gettext_noop("The content is too long.")),
    )

    due_date = fields.Date(
        load_default=None,
        allow_none=True,
        error_messages={"invalid": gettext_noop("Enter a valid date.")},
    )
    # «2026-12-06T09:00» (campo datetime-local del navegador): hora de la app, sin zona; la vista la localiza
    remind_at = fields.NaiveDateTime(
        load_default=None,
        allow_none=True,
        error_messages={"invalid": gettext_noop("Enter a valid date and time.")},
    )

    @pre_load
    def tidy(self, data, **kwargs):
        """«   » no es un título: los espacios se normalizan antes de validar. El contenido solo unifica
        los saltos de línea (un navegador de Windows envía \\r\\n)."""
        data = dict(data)
        if isinstance(data.get("title"), str):
            data["title"] = " ".join(data["title"].split())
        if isinstance(data.get("content"), str):
            data["content"] = data["content"].replace("\r\n", "\n").replace("\r", "\n")
        elif data.get("content") is None:
            data.pop("content", None)
        for key in ("due_date", "remind_at"):  # vacío = sin fecha
            if data.get(key) == "":
                data[key] = None
        return data
