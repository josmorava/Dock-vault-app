import time
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from django.conf import settings
from django.contrib.auth import logout
from django.shortcuts import redirect
from django.utils import translation
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from inertia import share

from utils.inertia_compat import share_flash

from . import reminders


def valid_language(code):
    return code if code in dict(settings.LANGUAGES) else None


class LocaleMiddleware:
    """Activa el idioma de cada petición. Prioridad:
    ?lang= → idioma guardado en el perfil → cookie `user_language` → idioma del navegador → español.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        language = valid_language(request.GET.get("lang"))
        if not language and request.user.is_authenticated:
            language = valid_language(getattr(request.user, "language", None))
        if not language:
            # cookie `user_language` y cabecera Accept-Language (LANGUAGE_COOKIE_NAME=user_language)
            language = translation.get_language_from_request(request, check_path=False)
        translation.activate(language)
        request.LANGUAGE_CODE = translation.get_language()
        response = self.get_response(request)
        response.headers.setdefault("Content-Language", translation.get_language() or "es")
        return response


class SessionActivityMiddleware:
    """Cierra la sesión tras N minutos sin actividad (N = ajuste de cada usuario).

    La última actividad vive en la propia sesión y se refresca como mucho una vez por minuto, así que
    no hay una escritura en la base de datos por cada petición.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if user.is_authenticated:
            now = time.time()
            last = request.session.get("last_activity")
            minutes = user.session_timeout_minutes or settings.DEFAULT_SESSION_TIMEOUT_MINUTES
            if last is not None and now - last > minutes * 60:
                logout(request)
                share_flash(request, error=_("Your session expired. Please sign in again."))
                return redirect("login")
            if last is None or now - last >= settings.SESSION_ACTIVITY_UPDATE_SECONDS:
                request.session["last_activity"] = now
                if request.session.session_key:
                    from apps.users import devices

                    devices.touch(request)  # «Dispositivos conectados»: última actividad
        return self.get_response(request)


class EmailVerifiedMiddleware:
    """Quien se registró y aún no confirmó su correo solo puede ver la página «Confirma tu correo» (y salir, o leer los
    términos). Lo demás lo manda allí. Las cuentas anteriores o creadas por el administrador ya vienen confirmadas."""

    ALLOWED = (
        "/verify-email",
        "/logout",
        "/terms",
        "/privacy",
        "/security/",
        "/i18n/",
        "/sw.js",
        "/manifest.webmanifest",
        "/favicon.ico",
        "/offline",
        "/s/",
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if (
            user.is_authenticated
            and not user.email_verified
            and not request.path.startswith(self.ALLOWED)
        ):
            return redirect("verify_email")
        return self.get_response(request)


class LoginNextMiddleware:
    """`login_required` manda a `/login?next=<URL de la petición>` sea cual sea el método. Si lo que caducó fue una
    **acción** (POST/PUT/DELETE: favorito, reemplazar archivo, eliminar…), esa URL solo acepta ese método y, al volver a
    entrar, el usuario recibiría un 405. En ese caso `next` pasa a ser la página en la que estaba (cabecera `Referer`,
    solo si es de este mismo sitio) o se quita si no la hay."""

    SAFE_METHODS = ("GET", "HEAD", "OPTIONS")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.method in self.SAFE_METHODS or response.status_code not in (
            301,
            302,
            303,
            307,
            308,
        ):
            return response
        parts = urlsplit(response.get("Location", ""))
        query = parse_qsl(parts.query)
        if parts.path.rstrip("/") != settings.LOGIN_URL.rstrip("/") or "next" not in dict(query):
            return response
        query = [(key, value) for key, value in query if key != "next"]
        if target := self._referer_path(request):
            query.append(("next", target))
        response["Location"] = urlunsplit(("", "", parts.path, urlencode(query), ""))
        return response

    @staticmethod
    def _referer_path(request):
        referer = urlsplit(request.META.get("HTTP_REFERER", ""))
        if referer.netloc != request.get_host():
            return ""
        path = referer.path + (f"?{referer.query}" if referer.query else "")
        allowed = url_has_allowed_host_and_scheme(path, allowed_hosts={request.get_host()})
        is_login = referer.path.rstrip("/") == settings.LOGIN_URL.rstrip("/")
        return (
            path
            if allowed and path.startswith("/") and not path.startswith("//") and not is_login
            else ""
        )


class BrandedNotFoundMiddleware:
    """Con `DEBUG=True` Django responde a un 404 con su página técnica («Page not found at …») y la 404 con el
    diseño de la app, que es la que se ve en producción, nunca se llega a ver. Mientras `SHOW_ERROR_PAGES` esté
    activo (por defecto en desarrollo) se sustituye solo esa página técnica por la de la app. Los errores 500 siguen
    mostrando la traza, que es lo que hace falta al programar."""

    SIGNATURE = b"<title>Page not found at"

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if (
            settings.DEBUG
            and settings.SHOW_ERROR_PAGES
            and response.status_code == 404
            and not getattr(response, "streaming", False)
            and self.SIGNATURE in response.content[:4000]
        ):
            from apps.core.views import error_404

            return error_404(request)
        return response


def _pinned(user):
    from apps.documents.serializers import pinned_shortcuts

    return pinned_shortcuts(user)


class SharedPropsMiddleware:
    """Props que ve TODA página de Inertia: idioma activo, idiomas disponibles y usuario."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        share(
            request,
            locale=translation.get_language() or settings.LANGUAGE_CODE,
            languages=[{"code": code, "name": name} for code, name in settings.LANGUAGES],
            auth={
                "user": {
                    "email": user.email,
                    "name": user.name,
                    "is_admin": user.is_admin or user.is_superuser,
                    "language": user.language,
                    "theme": user.dark_mode_preference,
                    "session_timeout_minutes": user.session_timeout_minutes,
                }
                if user.is_authenticated
                else None
            },
            # número de avisos pendientes (campana); se calcula solo si la respuesta es una página de Inertia
            reminders_count=(lambda: reminders.pending_count(user)) if user.is_authenticated else 0,
            # atajos fijados en el menú lateral (categorías y etiquetas)
            pinned=(lambda: _pinned(user)) if user.is_authenticated else [],
        )
        return self.get_response(request)
