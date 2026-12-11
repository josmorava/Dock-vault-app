"""Registro de cuentas nuevas: cuándo está abierto y cuántas altas se permiten por IP."""

import hashlib

from django.conf import settings

from apps.core import ratelimit
from apps.core.models import SiteSettings

WINDOW = 3600  # segundos que dura el contador de altas


def state() -> dict:
    """`server`: lo permite la configuración del servidor · `paused`: el administrador lo pausó · `open`: ambas."""
    server = bool(settings.ALLOW_SIGNUP)
    paused = SiteSettings.load().signup_paused
    return {"server": server, "paused": paused, "open": server and not paused}


def is_open() -> bool:
    return state()["open"]


def email_allowed(email: str) -> bool:
    """Máximo `SIGNUP_MAX_PER_EMAIL` intentos de alta por hora con el mismo correo."""
    digest = hashlib.sha256(email.lower().encode()).hexdigest()[:32]
    return ratelimit.hit(f"signup:email:{digest}", settings.SIGNUP_MAX_PER_EMAIL, WINDOW)


def allowed(ip: str | None) -> bool:
    """¿Esta IP todavía puede crear una cuenta? Máximo `SIGNUP_MAX_PER_IP` por hora."""
    return ratelimit.hit(f"signup:ip:{ip or '-'}", settings.SIGNUP_MAX_PER_IP, WINDOW)
