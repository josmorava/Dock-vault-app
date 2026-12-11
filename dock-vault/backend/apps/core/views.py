import json
import re

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.http import (
    require_GET,
    require_http_methods,
    require_POST,
    require_safe,
)
from inertia import location

from apps.core.decorators import json_format_required
from apps.core.logs import log_error, log_ok, log_rejected
from apps.users import activity, devices
from utils.inertia_compat import render_inertia, share_flash

from . import ratelimit, reminders


def _error_page(request, status, title, message):
    response = render_inertia(
        request,
        "Errors/Error",
        {"status": status, "title": title, "message": message},
    )
    response.status_code = status
    return response


def error_400(request, exception=None):
    return _error_page(request, 400, _("Bad request"), _("We could not understand that request."))


def error_403(request, exception=None):
    return _error_page(
        request, 403, _("Access denied"), _("You do not have permission to see this page.")
    )


def error_404(request, exception=None):
    return _error_page(
        request, 404, _("Page not found"), _("The page you are looking for does not exist.")
    )


def error_500(request):
    return _error_page(request, 500, _("Something went wrong"), _("Please try again in a moment."))


@require_safe
def favicon(request):
    """Los navegadores piden `/favicon.ico` en la raíz aunque la página declare sus iconos: se les da el de la app."""
    return redirect(static("favicon/favicon.ico"))


@require_safe
def service_worker(request):
    """`/sw.js` desde la raíz para que el service worker controle toda la app (avisos push)."""
    response = HttpResponse(
        render_to_string("sw.js", request=request), content_type="application/javascript"
    )
    response["Service-Worker-Allowed"] = "/"
    response["Cache-Control"] = "no-cache"
    return response


@require_safe
def web_manifest(request):
    """Manifiesto de la app instalable (PWA): desde la raíz, con los iconos de `static` y textos traducidos."""

    def icon(name, size, purpose):
        return {
            "src": static(f"favicon/{name}"),
            "sizes": size,
            "type": "image/png",
            "purpose": purpose,
        }

    data = {
        "id": "/",
        "name": "DocVault",
        "short_name": "DocVault",
        "description": _("Your important documents and notes, safe and at hand."),
        "lang": translation.get_language() or "es",
        "start_url": "/documents/",
        "scope": "/",
        "display": "standalone",
        "theme_color": "#FFE600",
        "background_color": "#F7F7F6",
        "icons": [
            icon("icon-192.png", "192x192", "any"),
            icon("icon-512.png", "512x512", "any"),
            icon("icon-192.png", "192x192", "maskable"),
            icon("icon-512.png", "512x512", "maskable"),
        ],
        "shortcuts": [
            {"name": _("Documents"), "url": "/documents/"},
            {"name": _("Notes"), "url": "/notes/"},
            {"name": _("Notices"), "url": "/reminders/"},
        ],
    }
    response = JsonResponse(data, json_dumps_params={"ensure_ascii": False})
    response["Content-Type"] = "application/manifest+json"
    response["Cache-Control"] = "no-cache"
    return response


@require_safe
def offline(request):
    """Página que el service worker guarda y muestra cuando no hay conexión (sin datos de nadie)."""
    return render(request, "offline.html")


@require_safe
def home(request):
    """La raíz del sitio (`/`): con sesión iniciada lleva a Documentos y sin ella, al login."""
    return redirect("documents:index" if request.user.is_authenticated else "login")


def lockout(request, credentials=None, *args, **kwargs):
    """Respuesta de django-axes cuando se supera el límite de intentos."""
    return HttpResponseRedirect(reverse("locked"))


@require_GET
def locked(request):
    return render_inertia(request, "Errors/Locked")


def _return_path(request, requested):
    """A dónde volver tras cambiar el idioma: la página donde se estaba (`next`, solo del propio sitio) o, si no, la
    anterior. Algunas páginas (los enlaces compartidos) no envían «referer», y sin `next` se acababa en el inicio."""
    if (
        isinstance(requested, str)
        and requested.startswith("/")
        and not requested.startswith("//")
        and url_has_allowed_host_and_scheme(
            requested, allowed_hosts={request.get_host()}, require_https=request.is_secure()
        )
    ):
        return requested
    return request.META.get("HTTP_REFERER") or "/"


CLIENT_ERROR_LIMIT = 20  # avisos de errores del navegador por IP cada 10 minutos
TOKENISH = re.compile(r"[A-Za-z0-9_-]{20,}")


def _clean(value, limit):
    return str(value or "")[:limit].replace("\n", " ").strip()


@require_POST
@json_format_required
def client_error(request):
    """Un error de JavaScript o de red que ocurrió en el navegador de alguien: se deja en el log del servidor para poder
    verlo con el resto. Solo guarda la página (sin parámetros, y con los tramos largos de la dirección tapados porque
    pueden ser tokens), el mensaje y el navegador. Limitado por IP; responde siempre 204."""
    ip = activity.client_ip(request) or "unknown"
    if ratelimit.hit(f"client-error:{ip}", CLIENT_ERROR_LIMIT, 600):
        try:
            body = json.loads(request.body or b"{}")
        except ValueError:
            body = {}
        if isinstance(body, dict):
            page = TOKENISH.sub("…", _clean(body.get("page"), 200).split("?")[0])
            log_error(
                "client",
                _clean(body.get("kind"), 20) or "error",
                request.user,
                _clean(body.get("message"), 300) or "sin mensaje",
                page=page or "-",
                where=_clean(body.get("where"), 120) or None,
                browser=devices.describe_device(request.META.get("HTTP_USER_AGENT", "")) or None,
            )
    return HttpResponse(status=204)


@require_POST
@json_format_required
def set_language(request):
    """Cambia el idioma: cookie `user_language` y, si hay sesión, el perfil. Recarga la página completa."""
    try:
        body = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        body = {}
    code = body.get("language") if isinstance(body, dict) else None
    back = _return_path(request, body.get("next") if isinstance(body, dict) else None)
    if code not in dict(settings.LANGUAGES):
        return redirect(back)
    if request.user.is_authenticated:
        request.user.language = code
        request.user.save(update_fields=["language"])
    translation.activate(code)
    # 409 + X-Inertia-Location: el navegador recarga la página completa (así el catálogo JS cambia de idioma)
    response = location(back)
    response.set_cookie(
        settings.LANGUAGE_COOKIE_NAME,
        code,
        max_age=settings.LANGUAGE_COOKIE_AGE,
        samesite="Lax",
        secure=not settings.DEBUG,
    )
    return response


# --- avisos ---------------------------------------------------------------------


@login_required
@require_http_methods(["GET"])
def reminders_page(request):
    return render_inertia(request, "Reminders/Index", reminders.collect(request.user))


@login_required
@require_http_methods(["POST"])
def reminder_seen(request, pk):
    """«Entendido»: el recordatorio deja de contar como pendiente (una nota ajena responde 404)."""
    from apps.notes.models import Note

    note = Note.objects.filter(pk=pk, owner=request.user, remind_at__isnull=False).first()
    if note is None:
        log_rejected(
            "reminders", "seen", request.user, "nota no encontrada o de otro usuario",
            causa="not_found", note_id=pk,
        )  # fmt: skip
        raise Http404
    note.reminder_seen_at = timezone.now()
    note.save(update_fields=["reminder_seen_at"])
    log_ok("reminders", "seen", request.user, "recordatorio marcado como visto", note_id=note.pk)
    return redirect("reminders")


@login_required
@require_http_methods(["POST"])
def reminders_seen_all(request):
    from apps.notes.models import Note

    count = Note.objects.filter(
        owner=request.user, remind_at__lte=timezone.now(), reminder_seen_at__isnull=True
    ).update(reminder_seen_at=timezone.now())
    log_ok("reminders", "seen_all", request.user, "recordatorios marcados como vistos", count=count)
    share_flash(request, success=_("Done."))
    return redirect("reminders")
