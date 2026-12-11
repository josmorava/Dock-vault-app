"""Enlaces firmados de los correos (confirmar el correo, cambiarlo, «No fui yo»): llevan los datos dentro, caducan y
no dependen de una tabla. Cada propósito tiene su propia sal, así que un enlace no vale para otra cosa."""

from django.conf import settings
from django.core import signing


def make(purpose: str, payload: dict) -> str:
    return signing.dumps(payload, salt=f"docvault.{purpose}", compress=True)


def read(purpose: str, token: str, max_age: int) -> dict | None:
    """Los datos del enlace, o `None` si es falso, está manipulado o caducó."""
    try:
        data = signing.loads(token, salt=f"docvault.{purpose}", max_age=max_age)
    except signing.BadSignature:
        return None
    return data if isinstance(data, dict) else None


def absolute(request, path: str) -> str:
    """La dirección completa de `path`: con `SITE_URL` si está configurada (así los correos apuntan al dominio real)."""
    return f"{settings.SITE_URL}{path}" if settings.SITE_URL else request.build_absolute_uri(path)
