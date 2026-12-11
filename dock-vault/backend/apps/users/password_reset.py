"""Restablecer la contraseña por correo.

El enlace lleva un token de Django (`default_token_generator`): vale 15 minutos (`PASSWORD_RESET_TIMEOUT`) y un solo
uso, porque depende del hash de la contraseña y de la última entrada. La respuesta de «Olvidé mi contraseña» es
siempre la misma exista o no la cuenta, para no revelar qué correos están registrados.
"""

import hashlib

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.urls import reverse
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.utils.translation import gettext as _

from apps.core import ratelimit

from . import mailer
from .models import User

WINDOW = 3600  # segundos que dura el contador de solicitudes


def _hit(key: str, limit: int) -> bool:
    """Cuenta una solicitud; `True` si todavía está dentro del límite de la última hora."""
    return ratelimit.hit(key, limit, WINDOW)


def allowed(email: str, ip: str | None) -> bool:
    """¿Se puede atender esta solicitud? Máximo `PASSWORD_RESET_MAX_PER_EMAIL` por correo y `…_PER_IP` por IP
    cada hora (las dos se cuentan siempre, para que el límite no dependa de si la cuenta existe)."""
    digest = hashlib.sha256(email.lower().encode()).hexdigest()[:32]
    by_email = _hit(f"pwreset:email:{digest}", settings.PASSWORD_RESET_MAX_PER_EMAIL)
    by_ip = _hit(f"pwreset:ip:{ip or '-'}", settings.PASSWORD_RESET_MAX_PER_IP)
    return by_email and by_ip


def find_user(email: str) -> User | None:
    return User.objects.filter(email__iexact=email, is_active=True).first()


def make_token(user: User) -> tuple[str, str]:
    return urlsafe_base64_encode(force_bytes(user.pk)), default_token_generator.make_token(user)


def user_from_token(uidb64: str, token: str) -> User | None:
    """La cuenta a la que pertenece el enlace, o `None` si el enlace es falso, ya se usó o caducó."""
    try:
        user = User.objects.filter(
            pk=force_str(urlsafe_base64_decode(uidb64)), is_active=True
        ).first()
    except (ValueError, TypeError, OverflowError, UnicodeDecodeError):
        return None
    if user is None or not default_token_generator.check_token(user, token):
        return None
    return user


def reset_url(request, user: User) -> str:
    uid, token = make_token(user)
    path = reverse("password_reset", args=[uid, token])
    return f"{settings.SITE_URL}{path}" if settings.SITE_URL else request.build_absolute_uri(path)


def send_reset_email(request, user: User) -> None:
    """Envía el correo de «Olvidé mi contraseña» con la plantilla general de los correos, en el idioma de la cuenta."""
    url = reset_url(request, user)
    minutes = settings.PASSWORD_RESET_TIMEOUT // 60
    with mailer.in_language(user) as lang:
        button = _("Choose a new password")
        content = {
            "subject": _("Reset your DocVault password"),
            "heading": button,
            "lines": [
                _(
                    "We received a request to reset the password of your DocVault account. Open this link to choose a new one:"
                )
            ],
            "button": button,
            "url": url,
            "notes": [
                _("The link works once and expires in %(minutes)s minutes.") % {"minutes": minutes},
                _(
                    "If you did not ask for this, ignore this message: your password stays the same."
                ),
            ],
            "footer": _(
                "You received this email because someone asked to reset the password of a DocVault account."
            ),
        }
    mailer.send_notice(to=user.email, lang=lang, name=user.name, **content)
