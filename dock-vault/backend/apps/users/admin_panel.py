"""Datos del panel de administración: cuentas, almacenamiento y actividad global.

El administrador ve **cuántos** documentos y notas tiene cada cuenta y **cuánto espacio** ocupa, nunca sus títulos ni su
contenido; en la actividad solo ve el tipo de objeto («documento», «nota»), no su nombre.
"""

import csv
from datetime import timedelta

from django.conf import settings
from django.db.models import Count, IntegerField, OuterRef, Q, Subquery, Sum
from django.db.models.functions import Coalesce, TruncDate
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_noop

from apps.documents.models import Document, ShareLink
from apps.notes.models import Note

from . import activity
from .models import Activity, User, UserSession

ACTIVE_DAYS = 30
ONLINE_MINUTES = 15
PAGE_SIZE = 25
CSV_LIMIT = 10_000

FAILED = {"login_failed", "two_factor_failed"}
SECURITY = {
    "device_not_me",
    "deletion_requested",
    "password_changed",
    "password_reset_requested",
    "password_reset_done",
    "password_reset_by_admin",
    "user_password_reset",
    "email_changed",
    "email_change_requested",
    "signup_paused",
    "signup_resumed",
    "user_suspended",
    "user_reactivated",
    "user_role_changed",
    "user_signed_out",
    "two_factor_enabled",
    "two_factor_disabled",
    "recovery_code_used",
    "recovery_codes_renewed",
    "user_two_factor_reset",
    "user_deletion_scheduled",
    "user_deletion_cancelled",
    "data_exported",
    "share_created",
    "share_used",
}
STATUSES = ("ok", "failed", "security")
KIND_LABELS = {
    "document": gettext_noop("Document"),
    "note": gettext_noop("Note"),
    "user": gettext_noop("Account"),
}


def status_of(action: str) -> str:
    if action in FAILED:
        return "failed"
    return "security" if action in SECURITY else "ok"


def _sum(model, field):
    return Coalesce(
        Subquery(
            model.all_objects.filter(owner=OuterRef("pk"))
            .order_by()
            .values("owner")
            .annotate(total=Sum(field))
            .values("total")[:1],
            output_field=IntegerField(),
        ),
        0,
    )


def _count(model):
    return Coalesce(
        Subquery(
            model.all_objects.filter(owner=OuterRef("pk"))
            .order_by()
            .values("owner")
            .annotate(total=Count("pk"))
            .values("total")[:1],
            output_field=IntegerField(),
        ),
        0,
    )


def accounts(query: str = "", page: int = 1):
    """Las cuentas con su espacio usado (incluye lo que está en la papelera: sigue ocupando)."""
    qs = User.objects.annotate(
        doc_count=_count(Document), note_count=_count(Note), storage=_sum(Document, "file_size")
    ).order_by("-date_joined")
    if query:
        qs = qs.filter(Q(email__icontains=query) | Q(name__icontains=query))
    total = qs.count()
    start = (max(page, 1) - 1) * PAGE_SIZE
    rows = list(qs[start : start + PAGE_SIZE])
    return rows, total


def serialize_account(user: User, current: User) -> dict:
    return {
        "id": str(user.pk),
        "name": user.name,
        "email": user.email,
        "is_admin": user.is_admin or user.is_superuser,
        "is_active": user.is_active,
        "email_verified": user.email_verified,
        "two_factor": user.totp_enabled,
        "joined": user.date_joined.isoformat(),
        "last_login": user.last_login.isoformat() if user.last_login else None,
        "documents": getattr(user, "doc_count", 0),
        "notes": getattr(user, "note_count", 0),
        "bytes": getattr(user, "storage", 0),
        "deletion_scheduled_at": user.deletion_scheduled_at.isoformat()
        if user.deletion_scheduled_at
        else None,
        "is_me": user.pk == current.pk,
    }


def overview() -> dict:
    now = timezone.now()
    active_since = now - timedelta(days=ACTIVE_DAYS)
    users = User.objects.all()
    per_day = {
        row["day"]: row["n"]
        for row in User.objects.filter(date_joined__gte=now - timedelta(days=13))
        .annotate(day=TruncDate("date_joined"))
        .values("day")
        .annotate(n=Count("pk"))
    }
    today = timezone.localdate()
    signups = [
        {
            "day": (today - timedelta(days=i)).isoformat(),
            "count": per_day.get(today - timedelta(days=i), 0),
        }
        for i in range(13, -1, -1)
    ]
    used = Document.all_objects.aggregate(total=Coalesce(Sum("file_size"), 0))["total"]
    return {
        "accounts": {
            "total": users.count(),
            "confirmed": users.filter(email_verified=True).count(),
            "unconfirmed": users.filter(email_verified=False).count(),
            "active_30d": users.filter(last_login__gte=active_since).count(),
            "online_now": UserSession.objects.filter(
                last_seen__gte=now - timedelta(minutes=ONLINE_MINUTES)
            )
            .values("owner")
            .distinct()
            .count(),
            "new_7d": users.filter(date_joined__gte=now - timedelta(days=7)).count(),
            "suspended": users.filter(is_active=False).count(),
            "pending_deletion": users.filter(deletion_scheduled_at__isnull=False).count(),
            "admins": users.filter(Q(is_admin=True) | Q(is_superuser=True)).count(),
        },
        "content": {
            "documents": Document.objects.count(),
            "in_trash": Document.all_objects.filter(deleted_at__isnull=False).count(),
            "notes": Note.objects.count(),
            "active_links": ShareLink.objects.filter(
                revoked_at__isnull=True, expires_at__gt=now
            ).count(),
        },
        "storage": {"bytes": used, "plan_bytes": settings.STORAGE_PLAN_GB * 1024**3},
        "security": {
            "failed_logins_24h": Activity.objects.filter(
                action="login_failed", created_at__gte=now - timedelta(hours=24)
            ).count(),
            "unknown_device_reports_30d": Activity.objects.filter(
                action="device_not_me", created_at__gte=now - timedelta(days=30)
            ).count(),
        },
        "signups": signups,
    }


# ── Actividad global ─────────────────────────────────────────────────────────────────────


def _parse_date(value: str):
    from datetime import date

    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def filter_activity(params):
    """El historial de todas las cuentas filtrado por usuario, acción, estado, fechas y texto (correo o nombre)."""
    qs = Activity.objects.select_related("owner")
    if user := params.get("user"):
        qs = qs.filter(owner_id=user) if len(user) == 36 else qs.none()
    if action := params.get("action"):
        qs = qs.filter(action=action)
    if status := params.get("status"):
        if status == "failed":
            qs = qs.filter(action__in=FAILED)
        elif status == "security":
            qs = qs.filter(action__in=SECURITY)
        elif status == "ok":
            qs = qs.exclude(action__in=FAILED | SECURITY)
    if start := _parse_date(params.get("from")):
        qs = qs.filter(created_at__date__gte=start)
    if end := _parse_date(params.get("to")):
        qs = qs.filter(created_at__date__lte=end)
    if q := (params.get("q") or "").strip():
        qs = qs.filter(
            Q(owner__email__icontains=q) | Q(owner__name__icontains=q) | Q(ip__startswith=q)
        )
    return qs


def serialize_entry(entry: Activity) -> dict:
    label = activity.ACTIONS.get(entry.action)
    return {
        "id": entry.pk,
        "user_id": str(entry.owner_id),
        "user": entry.owner.name or entry.owner.email,
        "email": entry.owner.email,
        "action": entry.action,
        "label": _(label) if label else entry.action,
        "kind": _(KIND_LABELS[entry.target_kind]) if entry.target_kind in KIND_LABELS else "",
        "status": status_of(entry.action),
        "at": entry.created_at.isoformat(),
        "device": entry.device,
        "ip": entry.ip or "",
    }


def action_choices() -> list[dict]:
    return sorted(
        ({"code": code, "label": _(label)} for code, label in activity.ACTIONS.items()),
        key=lambda item: item["label"].lower(),
    )


def _safe_cell(value) -> str:
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def write_csv(stream, qs) -> None:
    writer = csv.writer(stream)
    writer.writerow(["when", "user", "email", "action", "code", "status", "object", "device", "ip"])
    for entry in qs[:CSV_LIMIT]:
        item = serialize_entry(entry)
        writer.writerow(
            [
                timezone.localtime(entry.created_at).strftime("%Y-%m-%d %H:%M:%S"),
                _safe_cell(item["user"]),
                _safe_cell(item["email"]),
                _safe_cell(item["label"]),
                item["action"],
                item["status"],
                _safe_cell(item["kind"]),
                _safe_cell(item["device"]),
                item["ip"],
            ]
        )
