"""Registro de eventos en la consola del servidor, con el formato de Legalys App:

    app :: acción :: user=<email> :: mensaje :: clave=valor clave=valor

Sirve para interpretar qué pasó (y por qué falló) con `make logs`. Nunca se registran contraseñas,
contenido de archivos ni URLs firmadas. Ver `.docs/02-TRD.md` §12.
"""

import logging

logger = logging.getLogger("docvault")


def human_size(num_bytes):
    size = float(num_bytes or 0)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.0f}{unit}" if unit == "B" else f"{size:.1f}{unit}"
        size /= 1024
    return f"{size:.1f}GB"


def _value(value):
    if isinstance(value, bool):
        return "yes" if value else "no"
    text = str(value)
    return f'"{text}"' if (" " in text or not text) else text


def user_label(user):
    if user is None or not getattr(user, "is_authenticated", True):
        return "anonymous"
    return getattr(user, "email", None) or str(user)


def log_event(level, app, action, user, message, exc_info=False, **context):
    details = " ".join(
        f"{key}={_value(value)}" for key, value in context.items() if value is not None
    )
    logger.log(
        level,
        "%s :: %s :: user=%s :: %s%s",
        app,
        action,
        user_label(user),
        message,
        f" :: {details}" if details else "",
        exc_info=exc_info,
    )


def log_ok(app, action, user, message, **context):
    log_event(logging.INFO, app, action, user, message, **context)


def log_rejected(app, action, user, message, **context):
    """Algo que el usuario puede corregir (validación): WARNING con la causa."""
    log_event(logging.WARNING, app, action, user, message, **context)


def log_error(app, action, user, message, **context):
    """Fallo inesperado: ERROR con la traza."""
    log_event(logging.ERROR, app, action, user, message, exc_info=True, **context)
