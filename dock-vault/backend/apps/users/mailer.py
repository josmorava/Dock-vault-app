"""Correos de la cuenta con la plantilla de la app (texto + HTML, icono dentro del propio mensaje).

Cada función que arma un correo escribe sus textos dentro de `in_language(...)`, así salen en el idioma de la cuenta
aunque la petición esté en otro.
"""

from contextlib import contextmanager
from email.mime.image import MIMEImage
from pathlib import Path

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import translation
from django.utils.translation import gettext as _

# El icono va dentro del propio correo (adjunto en línea, `cid:`): no depende de una URL pública, así que se ve igual
# en local, en pruebas y en producción, y los clientes no piden permiso para «cargar imágenes».
LOGO_PATH = Path(settings.BASE_DIR) / "static" / "favicon" / "icon-192.png"  # el icono de la app
LOGO_CID = "docvault-logo"


@contextmanager
def in_language(user_or_code):
    code = getattr(user_or_code, "language", user_or_code) or settings.LANGUAGE_CODE
    with translation.override(code):
        yield code


def greeting(name: str) -> str:
    name = (name or "").strip()
    return _("Hello, %(name)s,") % {"name": name} if name else _("Hello,")


def send_notice(
    *,
    to: str,
    lang: str,
    subject: str,
    heading: str,
    name: str = "",
    lines: list[str],
    button: str = "",
    url: str = "",
    secondary_url: str = "",
    secondary_label: str = "",
    items: list[dict] | None = None,
    notes: list[str] | None = None,
    footer: str = "",
) -> None:
    """Envía un correo con título, saludo, párrafos, un botón opcional y notas al pie. Debe llamarse con los textos ya
    traducidos (dentro de `in_language`); el texto de reserva del enlace y el saludo se traducen aquí."""
    with translation.override(lang):
        hello = greeting(name)
        fallback = _("If the button does not work, copy this address into your browser:")
    text_parts = [hello, "", *lines]
    if url:
        text_parts += ["", url]
    if secondary_url:
        text_parts += ["", f"{secondary_label}: {secondary_url}"]
    for item in items or []:
        text_parts += ["", f"- {item['title']} · {item['detail']}", f"  {item['url']}"]
    text_parts += ["", *(notes or [])]
    html = render_to_string(
        "emails/notice.html",
        {
            "lang": lang,
            "subject": subject,
            "preheader": lines[0] if lines else "",
            "heading": heading,
            "greeting": hello,
            "lines": lines,
            "button": button,
            "url": url,
            "secondary_url": secondary_url,
            "secondary_label": secondary_label,
            "items": items or [],
            "notes": notes or [],
            "fallback": fallback,
            "footer": footer,
            "logo_cid": LOGO_CID,
        },
    )
    message = EmailMultiAlternatives(
        subject, "\n".join(text_parts), settings.DEFAULT_FROM_EMAIL, [to]
    )
    message.attach_alternative(html, "text/html")
    message.mixed_subtype = "related"
    logo = MIMEImage(LOGO_PATH.read_bytes(), _subtype="png")
    logo.add_header("Content-ID", f"<{LOGO_CID}>")
    logo.add_header("Content-Disposition", "inline", filename="docvault.png")
    message.attach(logo)
    message.send(fail_silently=False)
