"""Cloudflare Turnstile: comprobación anti-robots (gratis, sin puzzles). Con las dos claves vacías está desactivada
y todo pasa; con ellas, el formulario debe traer el token que genera el widget."""

import requests
from django.conf import settings

from .logs import log_error

VERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"


def enabled() -> bool:
    return bool(settings.TURNSTILE_SITE_KEY and settings.TURNSTILE_SECRET_KEY)


def site_key() -> str:
    return settings.TURNSTILE_SITE_KEY if enabled() else ""


def verify(token: str | None, ip: str | None = None) -> bool:
    if not enabled():
        return True
    if not token:
        return False
    try:
        response = requests.post(
            VERIFY_URL,
            data={"secret": settings.TURNSTILE_SECRET_KEY, "response": token, "remoteip": ip or ""},
            timeout=5,
        )
        return bool(response.json().get("success"))
    except (requests.RequestException, ValueError):
        log_error("core", "turnstile", None, "no se pudo comprobar el token")
        return False  # ante la duda, no se deja pasar
