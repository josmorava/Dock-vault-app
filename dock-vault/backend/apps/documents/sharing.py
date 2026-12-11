"""Enlaces temporales para compartir un documento con alguien sin cuenta.

El enlace lleva un token aleatorio de 256 bits; en la base solo se guarda su huella. Vale hasta que caduca, se revoca,
se agotan las descargas o el documento va a la papelera. Ver y descargar pasan siempre por la app (no se entrega la URL
del almacenamiento), así que se puede limitar y revocar; solo las descargas cuentan para el máximo.
"""

import hashlib
import secrets
from datetime import timedelta

from django.contrib.auth.hashers import check_password, make_password
from django.db.models import F
from django.utils import timezone

from apps.users import tokens

from .models import Document, ShareLink

DURATIONS = {
    "1h": timedelta(hours=1),
    "24h": timedelta(hours=24),
    "7d": timedelta(days=7),
    "30d": timedelta(days=30),
}
DOWNLOAD_CHOICES = (0, 1, 5)  # 0 = sin límite
OPEN_SECONDS = 1800  # cuánto dura abierto un enlace con contraseña tras escribirla bien
COOKIE = "dv_share"


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create(
    document: Document, expires: str, max_downloads: int, password: str = ""
) -> tuple[ShareLink, str]:
    token = secrets.token_urlsafe(32)
    link = ShareLink.objects.create(
        document=document,
        owner=document.owner,
        token_hash=hash_token(token),
        password_hash=make_password(password) if password else "",
        expires_at=timezone.now() + DURATIONS[expires],
        max_downloads=max_downloads or None,
    )
    return link, token


def find(token: str) -> ShareLink | None:
    return ShareLink.objects.filter(token_hash=hash_token(token or "")).first()


def usable(link: ShareLink | None, now=None) -> bool:
    if link is None or link.revoked_at is not None:
        return False
    if link.expires_at <= (now or timezone.now()):
        return False
    if link.max_downloads is not None and link.downloads >= link.max_downloads:
        return False
    return Document.objects.filter(pk=link.document_id).exists()  # fuera de la papelera


def document_of(link: ShareLink) -> Document:
    return Document.objects.get(pk=link.document_id)


def password_ok(link: ShareLink, password: str) -> bool:
    return not link.password_hash or check_password(password or "", link.password_hash)


def open_value(link: ShareLink) -> str:
    """Lo que se guarda en la cookie del visitante tras acertar la contraseña (firmado y atado a este enlace)."""
    return tokens.make("share_open", {"id": str(link.pk)})


def is_open(link: ShareLink, value: str | None) -> bool:
    """¿Puede ver y descargar? Sin contraseña, siempre; con ella, solo si la cookie firmada es de este enlace."""
    if not link.password_hash:
        return True
    data = tokens.read("share_open", value or "", OPEN_SECONDS)
    return bool(data) and data.get("id") == str(link.pk)


def consume(link: ShareLink) -> bool:
    """Cuenta una descarga sin pasarse del máximo aunque lleguen dos a la vez."""
    qs = ShareLink.objects.filter(pk=link.pk, revoked_at__isnull=True)
    if link.max_downloads is not None:
        qs = qs.filter(downloads__lt=link.max_downloads)
    changed = qs.update(downloads=F("downloads") + 1, last_used_at=timezone.now())
    return bool(changed)


def active_for(document: Document) -> list[ShareLink]:
    now = timezone.now()
    return [
        link
        for link in ShareLink.objects.filter(
            document=document, revoked_at__isnull=True, expires_at__gt=now
        )
        if link.max_downloads is None or link.downloads < link.max_downloads
    ]


def serialize(link: ShareLink) -> dict:
    return {
        "id": str(link.pk),
        "expires_at": link.expires_at.isoformat(),
        "max_downloads": link.max_downloads,
        "downloads": link.downloads,
        "has_password": bool(link.password_hash),
        "created_at": link.created_at.isoformat(),
    }
