"""Historial de actividad: registrar y mostrar lo que pasa en cada cuenta.

`record()` nunca rompe la operación que registra: si falla, solo deja la traza en el log del servidor.
"""

from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_noop

from apps.core.logs import log_error

from .models import Activity

# código → texto (msgid en inglés; se traduce al mostrarlo, en el idioma de quien lo mira)
ACTIONS = {
    "login": gettext_noop("Signed in"),
    "signed_up": gettext_noop("Created the account"),
    "signup_paused": gettext_noop("Paused new sign-ups"),
    "signup_resumed": gettext_noop("Resumed new sign-ups"),
    "login_failed": gettext_noop("Failed sign-in attempt"),
    "logout": gettext_noop("Signed out"),
    "password_changed": gettext_noop("Changed the password"),
    "password_reset_requested": gettext_noop("Asked to reset the password by email"),
    "password_reset_done": gettext_noop("Reset the password with the email link"),
    "password_reset_by_admin": gettext_noop("An administrator set a temporary password"),
    "user_password_reset": gettext_noop("Set a temporary password for a user"),
    "email_changed": gettext_noop("Changed the email"),
    "email_confirmed": gettext_noop("Confirmed the email"),
    "email_change_requested": gettext_noop("Asked to change the email"),
    "device_confirmed": gettext_noop("Confirmed a new device was them"),
    "device_not_me": gettext_noop("Reported an unknown sign-in; sessions closed"),
    "deletion_requested": gettext_noop("Scheduled the deletion of the account"),
    "deletion_cancelled": gettext_noop("Cancelled the deletion of the account"),
    "data_exported": gettext_noop("Downloaded a copy of their data"),
    "share_created": gettext_noop("Created a temporary link"),
    "share_revoked": gettext_noop("Revoked a temporary link"),
    "share_used": gettext_noop("Someone downloaded a document with a temporary link"),
    "user_suspended": gettext_noop("Suspended an account"),
    "user_reactivated": gettext_noop("Reactivated an account"),
    "user_role_changed": gettext_noop("Changed the role of an account"),
    "user_signed_out": gettext_noop("Signed an account out of all devices"),
    "user_deletion_scheduled": gettext_noop("Scheduled the deletion of an account"),
    "user_deletion_cancelled": gettext_noop("Cancelled the deletion of an account"),
    "activity_exported": gettext_noop("Exported the activity log"),
    "device_signed_out": gettext_noop("Signed out a device"),
    "two_factor_enabled": gettext_noop("Turned on two-step verification"),
    "two_factor_disabled": gettext_noop("Turned off two-step verification"),
    "two_factor_failed": gettext_noop("Wrong two-step verification code"),
    "recovery_code_used": gettext_noop("Signed in with a recovery code"),
    "recovery_codes_renewed": gettext_noop("Generated new recovery codes"),
    "user_two_factor_reset": gettext_noop("Turned off the two-step verification of an account"),
    "document_uploaded": gettext_noop("Uploaded a document"),
    "document_edited": gettext_noop("Edited a document"),
    "document_replaced": gettext_noop("Replaced the file of a document"),
    "document_downloaded": gettext_noop("Downloaded a document"),
    "back_saved": gettext_noop("Saved the back side of a document"),
    "back_removed": gettext_noop("Removed the back side of a document"),
    "document_trashed": gettext_noop("Moved a document to the trash"),
    "document_restored": gettext_noop("Restored a document from the trash"),
    "document_purged": gettext_noop("Permanently deleted a document"),
    "note_created": gettext_noop("Created a note"),
    "note_edited": gettext_noop("Edited a note"),
    "note_trashed": gettext_noop("Moved a note to the trash"),
    "note_restored": gettext_noop("Restored a note from the trash"),
    "note_purged": gettext_noop("Permanently deleted a note"),
    "trash_emptied": gettext_noop("Emptied the trash"),
}
SHOWN = 100  # entradas que se ven en Ajustes → Actividad (las más recientes)


def client_ip(request):
    """La IP de quien hace la petición. Detrás del proxy de producción, la que el proxy pone en
    `X-Forwarded-For` (solo si `USE_X_FORWARDED_FOR`, para que nadie pueda inventársela)."""
    if request is None:
        return None
    if getattr(settings, "USE_X_FORWARDED_FOR", False):
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip()
        if forwarded:
            return forwarded
    return request.META.get("REMOTE_ADDR") or None


def _target(obj):
    if obj is None:
        return "", None, ""
    kind = obj._meta.model_name  # document | note | user
    name = getattr(obj, "name", None) or getattr(obj, "title", None) or getattr(obj, "email", "")
    return kind, obj.pk, str(name)[:255]


def record(request, action, obj=None, *, user=None):
    """Anota `action` en el historial de `user` (por defecto, quien hace la petición)."""
    from .devices import describe_device

    owner = user or getattr(request, "user", None)
    if owner is None or not getattr(owner, "is_authenticated", False):
        return
    kind, target_id, name = _target(obj)
    try:
        Activity.objects.create(
            owner=owner,
            action=action,
            target_kind=kind,
            target_id=target_id,
            target_name=name,
            device=describe_device(request.META.get("HTTP_USER_AGENT", "")) if request else "",
            ip=client_ip(request),
        )
    except Exception:
        log_error("users", "activity", owner, "no se pudo guardar la actividad", action=action)


def _link(entry, active):
    if entry.target_id is None or entry.target_id not in active.get(entry.target_kind, set()):
        return None  # ya no existe o está en la papelera
    if entry.target_kind == "document":
        return f"/documents/{entry.target_id}/"
    if entry.target_kind == "note":
        return f"/notes/?open={entry.target_id}"
    return None


def recent(user, limit=SHOWN):
    """Lo que muestra Ajustes → Actividad, con enlace a lo que todavía existe (y no está en la papelera)."""
    from apps.documents.models import Document
    from apps.notes.models import Note

    entries = list(Activity.objects.filter(owner=user)[:limit])
    ids = {
        kind: {e.target_id for e in entries if e.target_kind == kind and e.target_id}
        for kind in ("document", "note")
    }
    active = {
        "document": set(
            Document.objects.filter(owner=user, pk__in=ids["document"]).values_list("pk", flat=True)
        ),
        "note": set(
            Note.objects.filter(owner=user, pk__in=ids["note"]).values_list("pk", flat=True)
        ),
    }
    return [
        {
            "id": e.pk,
            "action": e.action,
            "label": _(ACTIONS[e.action]) if e.action in ACTIONS else e.action,
            "target": e.target_name,
            "kind": e.target_kind,
            "url": _link(e, active),
            "device": e.device,
            "ip": e.ip or "",
            "at": e.created_at.isoformat(),
        }
        for e in entries
    ]


def purge_old(now=None):
    """Borra la actividad más vieja que `ACTIVITY_RETENTION_DAYS`. Devuelve cuántas entradas borró."""
    limit = (now or timezone.now()) - timedelta(days=settings.ACTIVITY_RETENTION_DAYS)
    count, _rows = Activity.objects.filter(created_at__lt=limit).delete()
    return count
