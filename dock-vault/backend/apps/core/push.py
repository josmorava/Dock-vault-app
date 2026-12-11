"""Notificaciones push (Web Push con VAPID, spec 03 D12–D14).

`send_due_notices()` lo ejecuta `manage.py send_reminders` (cada 15 min en producción, `make reminders` en
desarrollo). Cada aviso se envía una sola vez: al enviarlo se marca la fecha (`reminder_sent_at`,
`due_notified_at`, `expiry_notified_at`), y cambiar la fecha en la nota o el documento lo vuelve a armar.
Los logs llevan el id y el tipo, nunca el título.
"""

import json

from django.conf import settings
from django.utils import timezone, translation
from django.utils.translation import gettext as _
from django.utils.translation import gettext_noop
from pywebpush import WebPushException, webpush

from apps.documents.models import Document
from apps.notes.models import Note
from apps.users.models import PushSubscription

from .dates import soon_limit, today
from .logs import log_error, log_ok, log_rejected
from .reminders import document_url, note_url

PUSH_TTL = 24 * 60 * 60  # si el teléfono está apagado, el aviso espera hasta un día
GONE = (404, 410)  # la suscripción ya no existe: se borra
# Encabezado del aviso (D13); se traduce al idioma de cada persona al enviarlo
REMINDER = gettext_noop("Reminder")
EXPIRED = gettext_noop("Expired")
EXPIRING_SOON = gettext_noop("Expiring soon")


def configured():
    return bool(settings.VAPID_PUBLIC_KEY and settings.VAPID_PRIVATE_KEY)


def send(user, payload):
    """Envía a todos los dispositivos de la persona. Devuelve cuántos lo recibieron."""
    sent = 0
    for sub in PushSubscription.objects.filter(owner=user):
        try:
            webpush(
                subscription_info={
                    "endpoint": sub.endpoint,
                    "keys": {"p256dh": sub.p256dh, "auth": sub.auth},
                },
                data=json.dumps(payload),
                vapid_private_key=settings.VAPID_PRIVATE_KEY,
                vapid_claims={"sub": settings.VAPID_SUBJECT},
                ttl=PUSH_TTL,
            )
            sent += 1
        except WebPushException as exc:
            status = getattr(exc.response, "status_code", None)
            if status in GONE:
                sub.delete()
                log_rejected(
                    "push", "send", user, "suscripción caducada: se borra",
                    causa="gone", status=status,
                )  # fmt: skip
            else:
                log_error(
                    "push", "send", user, "el servicio de avisos rechazó el envío", status=status
                )
    return sent


def _payload(user, label, title, url):
    with translation.override(user.language):
        return {"title": _(label), "body": title, "url": url}


def _notify(item, user, label, title, url, kind):
    sent = send(user, _payload(user, label, title, url))
    log_ok("push", "notice", user, "aviso procesado", kind=kind, id=item.pk, devices=sent)


def send_due_notices():
    """Recordatorios que llegaron y notas/documentos que entran en «por vencer». Devuelve cuántos procesó."""
    if not configured():
        log_rejected(
            "push", "notice", None, "faltan las claves VAPID: no se envía nada", causa="no_vapid"
        )
        return 0
    now, day, limit = timezone.now(), today(), soon_limit()
    done = 0

    for note in Note.objects.filter(
        remind_at__lte=now, reminder_sent_at__isnull=True
    ).select_related("owner"):
        if note.reminder_seen_at is None:  # si ya lo vio en la app, no hace falta avisar
            _notify(note, note.owner, REMINDER, note.title, note_url(note), "reminder")
        Note.objects.filter(pk=note.pk).update(reminder_sent_at=now)
        done += 1

    for note in Note.objects.filter(
        due_date__lte=limit, due_notified_at__isnull=True
    ).select_related("owner"):
        label = EXPIRED if note.due_date < day else EXPIRING_SOON
        _notify(note, note.owner, label, note.title, note_url(note), "note_due")
        Note.objects.filter(pk=note.pk).update(due_notified_at=now)
        done += 1

    for doc in Document.objects.filter(
        expiration_date__lte=limit, expiry_notified_at__isnull=True
    ).select_related("owner"):
        label = EXPIRED if doc.expiration_date < day else EXPIRING_SOON
        _notify(doc, doc.owner, label, doc.name, document_url(doc), "document_due")
        Document.objects.filter(pk=doc.pk).update(expiry_notified_at=now)
        done += 1

    return done
