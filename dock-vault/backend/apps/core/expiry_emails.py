"""Correo de vencimientos: un resumen por persona con los documentos y notas que acaban de entrar en una etapa nueva.

Etapas de cada fecha: 1 «por vencer» (≤ 30 días), 2 «esta semana» (≤ 7 días) y 3 «vencido». Cada etapa avisa una
sola vez (`due_email_stage` / `expiry_email_stage`); cambiar la fecha vuelve a empezar. Lo ejecuta
`manage.py send_expiry_emails` una vez al día. Solo se escribe a cuentas activas con el correo confirmado y el aviso
encendido en Ajustes → Notificaciones. Si el correo falla, la etapa no se marca y se reintenta al día siguiente.
Los logs llevan cuántos elementos y nunca los títulos.
"""

from collections import defaultdict

from django.conf import settings
from django.urls import reverse
from django.utils import formats
from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from apps.documents.models import Document
from apps.notes.models import Note
from apps.users import mailer
from apps.users.models import User

from .dates import SOON_DAYS, soon_limit, today
from .logs import log_error, log_ok
from .reminders import document_url, note_url

WEEK_DAYS = 7
MAX_ITEMS = 25  # más que esto, el resto se resume en «y N más»


def stage_for(date, day) -> int:
    days = (date - day).days
    if days < 0:
        return 3
    if days <= WEEK_DAYS:
        return 2
    return 1 if days <= SOON_DAYS else 0


def _absolute(path: str) -> str:
    return f"{settings.SITE_URL or 'http://localhost:8010'}{path}"


def _detail(date, day) -> str:
    days = (date - day).days
    when = formats.date_format(date, "DATE_FORMAT")
    if days < 0:
        return ngettext(
            "Expired %(count)s day ago (%(date)s)", "Expired %(count)s days ago (%(date)s)", -days
        ) % {"count": -days, "date": when}
    if days == 0:
        return _("Expires today (%(date)s)") % {"date": when}
    return ngettext(
        "Expires in %(count)s day (%(date)s)", "Expires in %(count)s days (%(date)s)", days
    ) % {"count": days, "date": when}


def _pending_by_owner(day):
    """{id del dueño: [(modelo, objeto, fecha, etapa nueva)]} con lo que aún no se ha avisado en su etapa actual."""
    limit = soon_limit()
    found = defaultdict(list)
    sources = (
        (Note, "due_date", "due_email_stage", "title"),
        (Document, "expiration_date", "expiry_email_stage", "name"),
    )
    for model, date_field, stage_field, _title in sources:
        rows = model.objects.filter(
            **{f"{date_field}__lte": limit, f"{stage_field}__lt": 3},
            owner__is_active=True,
            owner__email_verified=True,
            owner__notify_expiry_email=True,
            owner__deletion_scheduled_at__isnull=True,
        ).select_related("owner")
        for obj in rows:
            date = getattr(obj, date_field)
            stage = stage_for(date, day)
            if stage > getattr(obj, stage_field):
                found[obj.owner_id].append((model, obj, date, stage))
    return found


def _send_digest(user: User, entries, day) -> bool:
    entries = sorted(entries, key=lambda e: (e[2], str(e[1])))
    with mailer.in_language(user) as lang:
        shown = entries[:MAX_ITEMS]
        items = [
            {
                "title": obj.title if model is Note else obj.name,
                "kind": _("Note") if model is Note else _("Document"),
                "detail": _detail(date, day),
                "url": _absolute(note_url(obj) if model is Note else document_url(obj)),
                "expired": date < day,
            }
            for model, obj, date, _stage in shown
        ]
        total = len(entries)
        subject = ngettext(
            "%(count)s expiration needs your attention",
            "%(count)s expirations need your attention",
            total,
        ) % {"count": total}
        lines = [_("These documents and notes are about to expire or have already expired:")]
        notes = [_("You can turn these emails off in Settings → Notifications.")]
        if total > len(shown):
            notes.insert(
                0,
                _("And %(count)s more. You will see all of them in DocVault.")
                % {"count": total - len(shown)},
            )
        content = {
            "subject": subject,
            "heading": _("Expiration notice"),
            "lines": lines,
            "items": items,
            "button": _("Open my notices"),
            "url": _absolute(reverse("reminders")),
            "notes": notes,
            "footer": _(
                "You received this email because of the expiration dates in your DocVault account."
            ),
        }
    try:
        mailer.send_notice(to=user.email, lang=lang, name=user.name, **content)
    except Exception:  # SMTP caído, credenciales mal puestas…
        log_error("expiry-email", "send", user, "no se pudo enviar el correo", items=total)
        return False
    return True


def send_due_emails() -> int:
    """Envía los resúmenes pendientes y marca las etapas. Devuelve cuántos correos salieron."""
    day = today()
    sent = 0
    for entries in _pending_by_owner(day).values():
        user = entries[0][1].owner
        if not _send_digest(user, entries, day):
            continue
        for model, obj, _date, stage in entries:
            field = "due_email_stage" if model is Note else "expiry_email_stage"
            model.objects.filter(pk=obj.pk).update(**{field: stage})
        log_ok("expiry-email", "send", user, "correo de vencimientos enviado", items=len(entries))
        sent += 1
    return sent
