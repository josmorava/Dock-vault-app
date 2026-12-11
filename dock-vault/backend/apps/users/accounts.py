"""Ciclo de vida de las cuentas: eliminación programada (14 días de gracia) y limpieza de las que nunca se confirmaron.

Lo ejecuta el planificador a través de `purge_trash`. Al borrar una cuenta se eliminan sus archivos del almacenamiento
(R2) y todas sus filas; las copias de seguridad antiguas expiran por su propia retención.
"""

from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import trash
from apps.core.logs import log_error, log_ok
from apps.documents.models import Document

from . import mailer
from .models import User


def is_last_admin(user: User) -> bool:
    """¿Es el único administrador activo? (No se le deja eliminarse ni degradarse.)"""
    if not (user.is_admin or user.is_superuser):
        return False
    others = User.objects.filter(is_active=True).exclude(pk=user.pk)
    return not (others.filter(is_admin=True) | others.filter(is_superuser=True)).exists()


def schedule_deletion(user: User, now=None) -> None:
    user.deletion_scheduled_at = (now or timezone.now()) + timedelta(
        days=settings.ACCOUNT_DELETION_GRACE_DAYS
    )
    user.save(update_fields=["deletion_scheduled_at"])


def send_scheduled_notice(request, user: User) -> None:
    from . import tokens

    login_url = tokens.absolute(request, reverse("login"))
    try:
        with mailer.in_language(user) as lang:
            date = f"{timezone.localtime(user.deletion_scheduled_at):%Y-%m-%d}"
            kwargs = {
                "subject": _("Your DocVault account will be deleted"),
                "heading": _("Account deletion scheduled"),
                "lines": [
                    _("Your account and everything in it will be deleted for good on %(date)s.")
                    % {"date": date},
                    _(
                        "If you change your mind, sign in before that date and the deletion is cancelled."
                    ),
                ],
                "button": _("Sign in"),
                "url": login_url,
                "footer": _(
                    "You received this email because someone asked to delete a DocVault account with this address."
                ),
            }
        mailer.send_notice(to=user.email, lang=lang, name=user.name, **kwargs)
    except Exception:
        log_error("users", "deletion", user, "no se pudo enviar el aviso")


def _erase(user: User) -> None:
    """Borra de verdad: archivos (también los de la papelera) y filas."""
    with transaction.atomic():
        for doc in Document.all_objects.filter(owner=user):
            trash.destroy(doc)
        user.delete()


def delete_due(now=None) -> int:
    """Elimina las cuentas cuyo plazo venció. Devuelve cuántas."""
    now = now or timezone.now()
    count = 0
    for user in User.objects.filter(deletion_scheduled_at__lte=now):
        if is_last_admin(user):
            log_error("users", "deletion", user, "no se elimina: es el último administrador")
            continue
        email, lang, name = user.email, user.language, user.name
        _erase(user)
        count += 1
        log_ok("users", "deletion", None, "cuenta eliminada", email=email)
        try:
            with mailer.in_language(lang) as code:
                kwargs = {
                    "subject": _("Your DocVault account was deleted"),
                    "heading": _("Account deleted"),
                    "lines": [
                        _("Your DocVault account and all its data were deleted, as you asked.")
                    ],
                    "footer": _(
                        "You received this email because a DocVault account with this address was deleted."
                    ),
                }
            mailer.send_notice(to=email, lang=code, name=name, **kwargs)
        except Exception:
            log_error("users", "deletion", None, "no se pudo enviar la confirmación", email=email)
    return count


def purge_unverified(now=None) -> int:
    """Borra las cuentas creadas por registro que nunca confirmaron el correo (no tienen datos que perder)."""
    limit = (now or timezone.now()) - timedelta(days=settings.UNVERIFIED_ACCOUNT_DAYS)
    stale = User.objects.filter(
        email_verified=False, date_joined__lt=limit, is_admin=False, is_superuser=False
    )
    count = 0
    for user in stale:
        _erase(user)
        count += 1
    return count
