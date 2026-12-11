"""Restablecer la contraseña por correo (spec 04 4.18).

El enlace lleva un token de Django (`default_token_generator`): vale 1 hora (`PASSWORD_RESET_TIMEOUT`) y un solo
uso, porque depende del hash de la contraseña y de la última entrada. La respuesta de «Olvidé mi contraseña» es
siempre la misma exista o no la cuenta, para no revelar qué correos están registrados.
"""

import hashlib
from email.mime.image import MIMEImage
from pathlib import Path

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.cache import cache
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import translation
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.utils.translation import gettext as _

from .models import User

LOGO_PATH = Path(settings.BASE_DIR) / "static" / "favicon" / "icon-192.png"  # el icono de la app
LOGO_CID = "docvault-logo"
WINDOW = 3600  # segundos que dura el contador de solicitudes


def _hit(key: str, limit: int) -> bool:
    """Cuenta una solicitud; `True` si todavía está dentro del límite de la última hora."""
    cache.add(key, 0, WINDOW)
    try:
        return cache.incr(key) <= limit
    except ValueError:  # la clave caducó justo ahora
        cache.set(key, 1, WINDOW)
        return True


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
    """Envía el correo (texto + HTML con la plantilla `templates/emails/password_reset.html`) en el idioma de la cuenta."""
    url = reset_url(request, user)
    minutes = settings.PASSWORD_RESET_TIMEOUT // 60
    lang = user.language or settings.LANGUAGE_CODE
    with translation.override(lang):
        subject = _("Reset your DocVault password")
        name = (user.name or "").strip()
        greeting = _("Hello, %(name)s,") % {"name": name} if name else _("Hello,")
        intro = _(
            "We received a request to reset the password of your DocVault account. Open this link to choose a new one:"
        )
        expiry = _("The link works once and expires in %(minutes)s minutes.") % {"minutes": minutes}
        ignore = _(
            "If you did not ask for this, ignore this message: your password stays the same."
        )
        button = _("Choose a new password")
        fallback = _("If the button does not work, copy this address into your browser:")
        footer = _(
            "You received this email because someone asked to reset the password of a DocVault account."
        )
    text = f"{greeting}\n\n{intro}\n\n{url}\n\n{expiry}\n{ignore}\n"
    html = render_to_string(
        "emails/password_reset.html",
        {
            "lang": lang,
            "subject": subject,
            "preheader": expiry,
            "heading": button,
            "greeting": greeting,
            "intro": intro,
            "button": button,
            "url": url,
            "expiry": expiry,
            "ignore": ignore,
            "fallback": fallback,
            "footer": footer,
            "logo_cid": LOGO_CID,
        },
    )
    message = EmailMultiAlternatives(subject, text, settings.DEFAULT_FROM_EMAIL, [user.email])
    message.attach_alternative(html, "text/html")
    # El icono va dentro del propio correo (adjunto en línea, `cid:`): no depende de una URL pública, así que se ve
    # igual en local, en pruebas y en producción, y los clientes no piden permiso para «cargar imágenes».
    message.mixed_subtype = "related"
    logo = MIMEImage(LOGO_PATH.read_bytes(), _subtype="png")
    logo.add_header("Content-ID", f"<{LOGO_CID}>")
    logo.add_header("Content-Disposition", "inline", filename="docvault.png")
    message.attach(logo)
    message.send(fail_silently=False)
