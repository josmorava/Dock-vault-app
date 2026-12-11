"""Dispositivos conectados (spec 04): qué navegadores tienen la sesión iniciada y cerrarlos a distancia.

Cada inicio de sesión crea un `UserSession` (señal `user_logged_in`); `SessionActivityMiddleware` actualiza su
«última actividad» como mucho una vez por minuto. Al listar se descartan las sesiones muertas: caducadas,
cerradas por inactividad o invalidadas por un cambio de contraseña.
"""

import re
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import HASH_SESSION_KEY, user_logged_in, user_logged_out, user_login_failed
from django.contrib.sessions.models import Session
from django.dispatch import receiver
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from django.utils.translation import gettext as _

from . import activity
from .models import User, UserSession

BROWSERS = (  # el orden importa: Edge y Opera también dicen «Chrome»; Chrome también dice «Safari»
    (r"Edg(e|A|iOS)?/", "Edge"),
    (r"OPR/|Opera", "Opera"),
    (r"SamsungBrowser/", "Samsung Internet"),
    (r"Firefox/|FxiOS/", "Firefox"),
    (r"Chrome/|CriOS/", "Chrome"),
    (r"Safari/", "Safari"),
)
SYSTEMS = (
    (r"iPhone", "iPhone"),
    (r"iPad", "iPad"),
    (r"Android", "Android"),
    (r"Windows", "Windows"),
    (r"Mac OS X|Macintosh", "macOS"),
    (r"CrOS", "ChromeOS"),
    (r"Linux", "Linux"),
)


def describe_device(user_agent):
    """«Chrome · macOS», «Safari · iPhone»… (o «Navegador desconocido»). Sin librerías: solo lo que se ve."""
    ua = user_agent or ""
    browser = next((name for pattern, name in BROWSERS if re.search(pattern, ua)), "")
    system = next((name for pattern, name in SYSTEMS if re.search(pattern, ua)), "")
    return " · ".join(part for part in (browser, system) if part)


def touch(request, user=None):
    """Crea o refresca el dispositivo de esta sesión (al iniciar sesión y una vez por minuto)."""
    user = user or getattr(request, "user", None)
    session = getattr(request, "session", None)
    key = session.session_key if session is not None else None
    if not key or user is None or not user.is_authenticated:
        return
    UserSession.objects.update_or_create(
        session_key=key,
        defaults={
            "owner": user,
            "user_agent": request.META.get("HTTP_USER_AGENT", "")[:300],
            "ip": activity.client_ip(request),
            "last_seen": timezone.now(),
        },
    )


@receiver(user_logged_in)
def _on_login(sender, request, user, **kwargs):
    if request is None:
        return
    touch(request, user)
    activity.record(request, "login", user=user)


@receiver(user_logged_out)
def _on_logout(sender, request, user, **kwargs):
    if request is None or user is None:
        return
    activity.record(request, "logout", user=user)
    if request.session.session_key:
        UserSession.objects.filter(session_key=request.session.session_key).delete()


@receiver(user_login_failed)
def _on_login_failed(sender, credentials, request=None, **kwargs):
    """Un intento fallido con el email de una cuenta queda en el historial de esa cuenta (sin la contraseña)."""
    email = (credentials or {}).get("username") or (credentials or {}).get("email") or ""
    user = User.objects.filter(email__iexact=email).first() if email else None
    if user is not None:
        activity.record(request, "login_failed", user=user)


def _alive(row, session, user, now):
    if session is None:
        return False
    data = session.get_decoded()
    if not constant_time_compare(str(data.get(HASH_SESSION_KEY, "")), user.get_session_auth_hash()):
        return False  # la contraseña cambió después de iniciar esa sesión
    minutes = user.session_timeout_minutes or settings.DEFAULT_SESSION_TIMEOUT_MINUTES
    return row.last_seen >= now - timedelta(minutes=minutes)  # si no, la cierra la inactividad


def connected(request):
    """Los dispositivos con la sesión abierta (el actual primero). Limpia de paso los que ya no valen."""
    user, now = request.user, timezone.now()
    rows = list(UserSession.objects.filter(owner=user))
    sessions = Session.objects.filter(
        session_key__in=[r.session_key for r in rows], expire_date__gt=now
    )
    live = {s.session_key: s for s in sessions}
    current = request.session.session_key
    result, dead = [], []
    for row in rows:
        if row.session_key == current or _alive(row, live.get(row.session_key), user, now):
            result.append(row)
        else:
            dead.append(row.session_key)
    if dead:
        Session.objects.filter(session_key__in=dead).delete()
        UserSession.objects.filter(session_key__in=dead).delete()
    result.sort(key=lambda r: (r.session_key != current, -r.last_seen.timestamp()))
    return [
        {
            "id": r.pk,
            "name": describe_device(r.user_agent) or _("Unknown browser"),
            "ip": r.ip or "",
            "since": r.created_at.isoformat(),
            "last_seen": r.last_seen.isoformat(),
            "current": r.session_key == current,
        }
        for r in result
    ]


def sign_out(user, rows):
    """Cierra esas sesiones: el navegador vuelve al login en su siguiente petición."""
    keys = [r.session_key for r in rows]
    Session.objects.filter(session_key__in=keys).delete()
    UserSession.objects.filter(owner=user, session_key__in=keys).delete()
    return len(keys)
