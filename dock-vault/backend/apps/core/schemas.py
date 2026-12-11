"""Ayudas para los esquemas Marshmallow: errores traducibles y conversión a {campo: mensaje}."""

from django.utils.translation import gettext as _
from django.utils.translation import gettext_noop
from marshmallow import Schema, ValidationError, fields, validate

# Los mensajes de Marshmallow son texto normal: se marcan con gettext_noop (para extraerlos a los .po)
# y se traducen al idioma activo cuando se arma la respuesta (flatten_errors).
REQUIRED = gettext_noop("This field is required.")
INVALID_EMAIL = gettext_noop("Enter a valid email address.")


def text(**kwargs):
    """Texto obligatorio y no vacío."""
    kwargs.setdefault("validate", validate.Length(min=1, error=REQUIRED))
    return fields.Str(error_messages={"required": REQUIRED, "null": REQUIRED}, **kwargs)


def email(**kwargs):
    return fields.Email(
        error_messages={"required": REQUIRED, "null": REQUIRED, "invalid": INVALID_EMAIL}, **kwargs
    )


def flatten_errors(err: ValidationError, prefix: str = "") -> dict[str, str]:
    """{"email": ["Not a valid email address."]} → {"<prefix>email": "Not a valid email address."}

    El prefijo identifica el formulario cuando una página tiene varios con campos del mismo nombre.
    """
    flat = {}
    for field, messages in err.normalized_messages().items():
        if isinstance(messages, dict):
            messages = [
                m for sub in messages.values() for m in (sub if isinstance(sub, list) else [sub])
            ]
        message = messages[0] if isinstance(messages, list) and messages else messages
        flat[f"{prefix}{field}"] = _(str(message))
    return flat


class BaseSchema(Schema):
    class Meta:
        # Los campos desconocidos se ignoran (Inertia puede mandar extras)
        unknown = "exclude"
