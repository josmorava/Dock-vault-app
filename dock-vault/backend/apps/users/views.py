import json
import time

from axes.utils import reset as reset_lockout
from django.conf import settings
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.utils.translation import ngettext
from django.views.decorators.http import require_http_methods, require_POST
from inertia import location
from marshmallow import ValidationError

from apps.core import push, reminders, turnstile
from apps.core.decorators import admin_required, json_format_required
from apps.core.logs import log_error, log_ok, log_rejected
from apps.core.models import SiteSettings
from apps.core.navigation import back_to
from apps.core.schemas import flatten_errors
from apps.documents.organization import organization_props
from utils.inertia_compat import render_inertia, share_flash

from . import (
    activity,
    antiabuse,
    devices,
    password_reset,
    security,
    serializers,
    signup,
    two_factor,
)
from .models import PushSubscription, User

# Prefijos de errores por formulario (la página de Ajustes tiene varios formularios)
EMAIL, PASSWORD, SESSION, NEW_USER = "email_change.", "password_change.", "session.", "new_user."
REGISTER = "register."
PENDING_TWO_FACTOR = "two_factor_pending"  # clave de sesión: contraseña acertada, falta el código


def _settings(request):
    """Vuelve a Ajustes en la misma pestaña (`?tab=`)."""
    return redirect(back_to(request, reverse("settings"), same_page=True))


def _fail(request, route, errors, message=None):
    share_flash(request, error=message or _("Please fix the errors below."), errors=errors)
    return _settings(request) if route == "settings" else redirect(route)


def _notify_pending(request, user):
    """Aviso al entrar: «Tienes N avisos pendientes» si hay recordatorios o vencimientos."""
    count = reminders.pending_count(user)
    if count:
        message = ngettext(
            "You have %(count)s pending notice.", "You have %(count)s pending notices.", count
        ) % {"count": count}
        share_flash(request, success=message)


@require_http_methods(["GET", "POST"])
@json_format_required
def login_view(request):
    if request.method == "GET":
        if request.user.is_authenticated:
            return redirect("documents:index")
        return render_inertia(
            request,
            "Auth/Login",
            {
                "next": request.GET.get("next", ""),
                # tras restablecer la contraseña: aviso fijo en la tarjeta (un aviso de 7 s se puede perder)
                "password_updated": request.GET.get("password_updated") == "1",
                "allow_signup": signup.is_open(),
                "turnstile_site_key": turnstile.site_key(),
                "terms_version": settings.TERMS_VERSION,
                "side": "login",
            },
        )

    try:
        data = serializers.LoginSchema().loads(request.body)
    except ValidationError as err:
        return _fail(request, "login", flatten_errors(err))

    user = authenticate(request, username=data["email"], password=data["password"])
    if user is None:
        return _fail(request, "login", {}, _("Invalid credentials."))

    page_language = translation.get_language()  # el de la página de login (aún sin sesión)
    target = request.GET.get("next") or request.POST.get("next") or ""
    if not (target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()})):
        target = reverse("documents:index")
    if user.totp_enabled and not two_factor.is_trusted(request, user):
        # Contraseña correcta, pero falta el segundo paso: la sesión aún no se abre
        request.session[PENDING_TWO_FACTOR] = {
            "uid": str(user.pk),
            "next": target,
            "lang": page_language,
            "at": time.time(),
            "fails": 0,
        }
        return redirect("two_factor")
    return complete_login(request, user, target, page_language)


def complete_login(request, user, target, page_language):
    """Abre la sesión y deja todo lo que acompaña a un inicio de sesión correcto."""
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    request.session["last_activity"] = time.time()
    _notify_pending(request, user)
    if user.deletion_scheduled_at:
        user.deletion_scheduled_at = None
        user.save(update_fields=["deletion_scheduled_at"])
        activity.record(request, "deletion_cancelled")
        share_flash(request, success=_("Welcome back. The deletion of your account was cancelled."))
    if user.language and user.language != page_language:
        # La página de login se cargó en otro idioma (cookie o navegador): recarga completa para que
        # también el catálogo de traducciones del frontend pase al idioma del perfil.
        response = location(target)
        response.set_cookie(
            settings.LANGUAGE_COOKIE_NAME,
            user.language,
            max_age=settings.LANGUAGE_COOKIE_AGE,
            samesite="Lax",
            secure=not settings.DEBUG,
        )
    else:
        response = redirect(target)
    security.remember_device(request, response, user)
    return response


@require_http_methods(["GET", "POST"])
@json_format_required
def register(request):
    """Crear una cuenta propia. Solo existe mientras el registro está abierto (`ALLOW_SIGNUP` y sin pausa); si no, 404."""
    if not signup.is_open():
        raise Http404
    if request.method == "GET":
        if request.user.is_authenticated:
            return redirect("documents:index")
        return render_inertia(
            request,
            "Auth/Login",
            {
                "next": "",
                "password_updated": False,
                "allow_signup": True,
                "turnstile_site_key": turnstile.site_key(),
                "terms_version": settings.TERMS_VERSION,
                "side": "register",
            },
        )

    ip = activity.client_ip(request)
    if not signup.allowed(ip):
        log_rejected("users", "signup", None, "demasiadas altas", causa="rate_limit", ip=ip)
        return _fail(
            request,
            "register",
            {},
            _("Too many accounts created from this connection. Try again later."),
        )
    try:
        data = serializers.RegisterSchema().loads(request.body)
    except ValidationError as err:
        return _fail(request, "register", flatten_errors(err, REGISTER))
    email = data["email"].strip()
    if antiabuse.honeypot_tripped(data["website"]):
        log_rejected("users", "signup", None, "campo trampa", causa="honeypot", ip=ip)
        return redirect("login")  # un robot no debe saber que lo descubrimos
    if not turnstile.verify(data["turnstile"], ip):
        log_rejected("users", "signup", None, "comprobación anti-robots", causa="turnstile", ip=ip)
        return _fail(request, "register", {}, _("We could not verify you are a person. Try again."))
    if not data["accept_terms"]:
        return _fail(
            request,
            "register",
            {f"{REGISTER}accept_terms": _("You must accept the terms and the privacy policy.")},
        )
    if antiabuse.is_disposable(email):
        log_rejected("users", "signup", None, "correo desechable", causa="disposable", ip=ip)
        return _fail(
            request,
            "register",
            {f"{REGISTER}email": _("Temporary email addresses are not allowed. Use your own.")},
        )
    if not signup.email_allowed(email):
        return _fail(
            request, "register", {}, _("Too many attempts with this email. Try again later.")
        )
    if User.objects.filter(email__iexact=email).exists():
        return _fail(
            request, "register", {f"{REGISTER}email": _("That email is already registered.")}
        )
    candidate = User(username=email, email=email, name=data["name"].strip())
    try:
        validate_password(data["password"], user=candidate)
    except DjangoValidationError as exc:
        return _fail(request, "register", {f"{REGISTER}password": " ".join(exc.messages)})
    language = translation.get_language() or settings.LANGUAGE_CODE
    codes = [code for code, _name in settings.LANGUAGES]
    user = User.objects.create_user(
        username=email,
        email=email,
        name=candidate.name,
        password=data["password"],
        language=language if language in codes else settings.LANGUAGE_CODE,
        email_verified=False,
        terms_version=settings.TERMS_VERSION,
        terms_accepted_at=timezone.now(),
    )
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    request.session["last_activity"] = time.time()
    activity.record(request, "signed_up", user=user)
    log_ok("users", "signup", user, "cuenta creada", ip=ip)
    security.send_verification(request, user)
    response = redirect("verify_email")
    security.remember_device(request, response, user)
    return response


@require_POST
def logout_view(request):
    logout(request)
    return redirect("login")


# --- Restablecer la contraseña por correo -------------------------------------------


@require_http_methods(["GET", "POST"])
@json_format_required
def forgot_password(request):
    """«Olvidé mi contraseña»: pide el correo y, si hay una cuenta, le envía el enlace. La respuesta es siempre la
    misma (exista o no la cuenta) y hay un límite de solicitudes por hora, para no revelar qué correos existen."""
    if request.method == "GET":
        if request.user.is_authenticated:
            return redirect("documents:index")
        return render_inertia(
            request,
            "Auth/ForgotPassword",
            {
                "sent": request.GET.get("sent") == "1",
                "turnstile_site_key": turnstile.site_key(),
                "expires_minutes": settings.PASSWORD_RESET_TIMEOUT // 60,
            },
        )

    try:
        data = serializers.ForgotPasswordSchema().loads(request.body)
    except ValidationError as err:
        return _fail(request, "forgot_password", flatten_errors(err))
    email, ip = data["email"], activity.client_ip(request)
    if antiabuse.honeypot_tripped(data["website"]) or not turnstile.verify(data["turnstile"], ip):
        log_rejected("users", "password-reset-request", None, "anti-robots", causa="bot", ip=ip)
    elif not password_reset.allowed(email, ip):
        log_rejected(
            "users",
            "password-reset-request",
            None,
            "demasiadas solicitudes",
            causa="rate_limit",
            ip=ip,
        )
    else:
        user = password_reset.find_user(email)
        if user is None:
            log_rejected(
                "users", "password-reset-request", None, "sin cuenta", causa="unknown_email", ip=ip
            )
        else:
            try:
                password_reset.send_reset_email(request, user)
            except Exception:  # SMTP caído, credenciales mal puestas… la persona no debe notarlo (ni saber si existe)
                log_error("users", "password-reset-request", user, "no se pudo enviar el correo")
            else:
                log_ok(
                    "users",
                    "password-reset-request",
                    user,
                    "correo de restablecimiento enviado",
                    ip=ip,
                )
                activity.record(request, "password_reset_requested", user=user)
    return redirect(f"{reverse('forgot_password')}?sent=1")


@require_http_methods(["GET", "POST"])
@json_format_required
def reset_password(request, uidb64, token):
    """Página a la que lleva el enlace del correo: elegir la nueva contraseña. El enlace vale una vez y caduca."""
    user = password_reset.user_from_token(uidb64, token)
    if request.method == "GET":
        return render_inertia(request, "Auth/ResetPassword", {"valid": user is not None})

    here = request.path
    if user is None:
        log_rejected(
            "users", "password-reset", None, "enlace no válido o caducado", causa="bad_token"
        )
        return redirect(here)
    try:
        data = serializers.ResetPasswordSchema().loads(request.body)
    except ValidationError as err:
        share_flash(request, error=_("Please fix the errors below."), errors=flatten_errors(err))
        return redirect(here)
    try:
        validate_password(data["new_password"], user=user)
    except DjangoValidationError as exc:
        share_flash(
            request,
            error=_("Please fix the errors below."),
            errors={"new_password": " ".join(exc.messages)},
        )
        return redirect(here)
    user.set_password(data["new_password"])
    user.save(update_fields=["password"])
    closed = devices.sign_out(
        user, list(user.devices.all())
    )  # nadie queda dentro con la contraseña vieja
    reset_lockout(
        username=user.email
    )  # si estaba bloqueada por intentos fallidos, vuelve a poder entrar
    activity.record(request, "password_reset_done", user=user)
    log_ok(
        "users", "password-reset", user, "contraseña restablecida con el enlace", sessions=closed
    )
    return redirect(f"{reverse('login')}?password_updated=1")


@login_required
@require_http_methods(["GET"])
def settings_page(request):
    props = organization_props(request.user)  # pestaña «Organización»
    if request.user.is_admin or request.user.is_superuser:
        props["users"] = [
            {**u, "is_admin": u["is_admin"] or u["is_superuser"]}
            for u in User.objects.order_by("email").values(
                "id", "email", "name", "is_admin", "is_superuser"
            )
        ]
    if request.user.is_admin or request.user.is_superuser:
        props["signup"] = signup.state()  # interruptor «Registro de cuentas nuevas»
    props["admin_password_reset"] = settings.ALLOW_ADMIN_PASSWORD_RESET  # temporal
    props["account"] = {  # Ajustes → Seguridad
        "pending_email": request.user.pending_email,
        "notify_new_device": request.user.notify_new_device,
        "deletion_scheduled_at": request.user.deletion_scheduled_at.isoformat()
        if request.user.deletion_scheduled_at
        else None,
        "terms_version": request.user.terms_version,
        "notify_expiry_email": request.user.notify_expiry_email,
    }
    props["two_factor"] = two_factor.settings_props(request)  # Ajustes → Seguridad
    props["devices"] = devices.connected(request)  # Ajustes → Actividad
    props["activity"] = activity.recent(request.user)
    props["push"] = {  # Ajustes → Notificaciones
        "public_key": settings.VAPID_PUBLIC_KEY if push.configured() else "",
        "devices": PushSubscription.objects.filter(owner=request.user).count(),
    }
    return render_inertia(request, "Settings/Index", props)


@login_required
@require_http_methods(["PUT"])
@json_format_required
def update_profile(request):
    try:
        data = serializers.ProfileSchema().loads(request.body)
    except ValidationError as err:
        return _fail(request, "settings", flatten_errors(err))
    user = request.user
    user.name = data["name"].strip()
    if data["language"]:
        user.language = data["language"]
    if data["theme"]:
        user.dark_mode_preference = data["theme"]
    user.save(update_fields=["name", "language", "dark_mode_preference"])
    share_flash(request, success=_("Saved."))
    return _settings(request)


@login_required
@require_http_methods(["PUT"])
@json_format_required
def update_email(request):
    try:
        data = serializers.EmailChangeSchema().loads(request.body)
    except ValidationError as err:
        return _fail(request, "settings", flatten_errors(err, EMAIL))
    user = request.user
    if not user.check_password(data["current_password"]):
        return _fail(
            request, "settings", {f"{EMAIL}current_password": _("Current password is incorrect.")}
        )
    email = data["email"].strip()
    if User.objects.exclude(pk=user.pk).filter(email__iexact=email).exists():
        return _fail(request, "settings", {f"{EMAIL}email": _("That email is already in use.")})
    if email.lower() == user.email.lower():
        return _fail(request, "settings", {f"{EMAIL}email": _("That is already your email.")})
    if antiabuse.is_disposable(email):
        return _fail(
            request,
            "settings",
            {f"{EMAIL}email": _("Temporary email addresses are not allowed. Use your own.")},
        )
    sent = security.start_email_change(request, user, email)
    activity.record(request, "email_change_requested")
    if sent:
        share_flash(
            request,
            success=_(
                "We sent a confirmation link to the new email. Until you open it, your email does not change."
            ),
        )
    else:
        share_flash(request, error=_("We could not send the email. Try again later."))
    return _settings(request)


@login_required
@require_http_methods(["PUT"])
@json_format_required
def update_password(request):
    try:
        data = serializers.PasswordChangeSchema().loads(request.body)
    except ValidationError as err:
        return _fail(request, "settings", flatten_errors(err, PASSWORD))
    user = request.user
    if not user.check_password(data["current_password"]):
        return _fail(
            request,
            "settings",
            {f"{PASSWORD}current_password": _("Current password is incorrect.")},
        )
    try:
        validate_password(data["new_password"], user=user)
    except DjangoValidationError as exc:
        return _fail(request, "settings", {f"{PASSWORD}new_password": " ".join(exc.messages)})
    user.set_password(data["new_password"])
    user.save(update_fields=["password"])
    update_session_auth_hash(request, user)  # no cierra la sesión actual (las demás sí)
    devices.touch(request)  # la sesión cambió de clave al actualizar la contraseña
    activity.record(request, "password_changed")
    share_flash(request, success=_("Password updated."))
    return _settings(request)


@login_required
@require_http_methods(["PUT"])
@json_format_required
def update_session_timeout(request):
    try:
        data = serializers.SessionTimeoutSchema().loads(request.body)
    except ValidationError as err:
        return _fail(request, "settings", flatten_errors(err, SESSION))
    request.user.session_timeout_minutes = data["session_timeout_minutes"]
    request.user.save(update_fields=["session_timeout_minutes"])
    share_flash(request, success=_("Saved."))
    return _settings(request)


@login_required
@admin_required
@require_POST
@json_format_required
def create_user(request):
    try:
        data = serializers.UserCreateSchema().loads(request.body)
    except ValidationError as err:
        return _fail(request, "settings", flatten_errors(err, NEW_USER))
    email = data["email"].strip()
    if User.objects.filter(email__iexact=email).exists():
        return _fail(
            request, "settings", {f"{NEW_USER}email": _("That email is already registered.")}
        )
    try:
        validate_password(data["password"])
    except DjangoValidationError as exc:
        return _fail(request, "settings", {f"{NEW_USER}password": " ".join(exc.messages)})
    User.objects.create_user(
        username=email, email=email, name=data["name"].strip(), password=data["password"]
    )
    share_flash(request, success=_("User created."))
    return _settings(request)


@login_required
@admin_required
@require_http_methods(["PUT"])
@json_format_required
def update_signup(request):
    """Pausar o reanudar el registro de cuentas nuevas. No cambia la configuración del servidor: si esta lo tiene
    cerrado, el registro sigue cerrado aunque aquí se reanude."""
    try:
        paused = serializers.SignupPauseSchema().loads(request.body)["paused"]
    except ValidationError as err:
        return _fail(request, "settings", flatten_errors(err))
    row = SiteSettings.load()
    row.signup_paused = paused
    row.save(update_fields=["signup_paused"])
    activity.record(request, "signup_paused" if paused else "signup_resumed")
    log_ok(
        "users",
        "signup-switch",
        request.user,
        "registro pausado" if paused else "registro reanudado",
    )
    share_flash(request, success=_("Sign-ups paused.") if paused else _("Sign-ups resumed."))
    return _settings(request)


@login_required
@require_POST
@json_format_required
def reset_user_password(request, pk):
    """TEMPORAL: el admin pone una contraseña temporal a otra cuenta. Se apaga en producción con
    `ALLOW_ADMIN_PASSWORD_RESET` (por defecto solo con DEBUG). Cierra todas las sesiones de esa cuenta."""
    if not settings.ALLOW_ADMIN_PASSWORD_RESET or not (
        request.user.is_admin or request.user.is_superuser
    ):
        log_rejected(
            "users", "password-reset", request.user, "no permitido", causa="forbidden", target=pk
        )
        raise Http404
    target = User.objects.filter(pk=pk).exclude(pk=request.user.pk).first()
    if target is None:
        raise Http404
    try:
        password = str(json.loads(request.body or b"{}").get("password") or "")
    except (ValueError, AttributeError):
        password = ""
    errors_key = f"reset_{target.pk}.password"
    if not password:
        return _fail(request, "settings", {errors_key: _("Enter a temporary password.")})
    try:
        validate_password(password, target)
    except DjangoValidationError as exc:
        return _fail(request, "settings", {errors_key: " ".join(exc.messages)})
    target.set_password(password)
    target.save(update_fields=["password"])
    closed = devices.sign_out(target, list(target.devices.all()))  # sus sesiones dejan de valer
    log_ok(
        "users",
        "password-reset",
        request.user,
        "contraseña temporal puesta",
        target=target.email,
        sessions=closed,
    )
    activity.record(request, "user_password_reset", target)
    activity.record(request, "password_reset_by_admin", user=target)
    share_flash(
        request,
        success=_("Temporary password set. Give it to the person and ask them to change it."),
    )
    return _settings(request)


# --- Dispositivos conectados -----------------------------------------------------------


@login_required
@require_POST
def sign_out_device(request, pk):
    """Cierra la sesión de otro dispositivo (el actual se cierra con «Cerrar sesión»)."""
    row = (
        request.user.devices.filter(pk=pk).exclude(session_key=request.session.session_key).first()
    )
    if row is None:
        raise Http404
    name = devices.describe_device(row.user_agent)
    devices.sign_out(request.user, [row])
    log_ok(
        "users", "device-signout", request.user, "sesión cerrada en otro dispositivo", device=name
    )
    activity.record(request, "device_signed_out")
    share_flash(request, success=_("That device was signed out."))
    return _settings(request)


@login_required
@require_POST
def sign_out_other_devices(request):
    rows = list(request.user.devices.exclude(session_key=request.session.session_key))
    count = devices.sign_out(request.user, rows)
    log_ok(
        "users",
        "device-signout",
        request.user,
        "sesiones cerradas en los demás dispositivos",
        count=count,
    )
    if count:
        activity.record(request, "device_signed_out")
    share_flash(
        request,
        success=ngettext("%(count)s device signed out.", "%(count)s devices signed out.", count)
        % {"count": count},
    )
    return _settings(request)


# --- Notificaciones push ----------------------------------------------------------


def _push_body(request):
    data = json.loads(request.body or b"{}")
    keys = data.get("keys") or {}
    return (
        str(data.get("endpoint") or ""),
        str(keys.get("p256dh") or ""),
        str(keys.get("auth") or ""),
    )


@login_required
@require_POST
@json_format_required
def push_subscribe(request):
    """Guarda este navegador para recibir avisos. Si el endpoint ya existía (de esta u otra cuenta), pasa a esta."""
    endpoint, p256dh, auth = _push_body(request)
    if not push.configured() or not endpoint.startswith("https://") or not p256dh or not auth:
        log_rejected(
            "push", "subscribe", request.user, "suscripción no válida",
            causa="invalid" if push.configured() else "no_vapid",
        )  # fmt: skip
        share_flash(request, error=_("Notifications could not be turned on."))
        return _settings(request)
    PushSubscription.objects.update_or_create(
        endpoint=endpoint[:1000],
        defaults={
            "owner": request.user,
            "p256dh": p256dh[:255],
            "auth": auth[:255],
            "user_agent": request.META.get("HTTP_USER_AGENT", "")[:255],
        },
    )
    log_ok("push", "subscribe", request.user, "dispositivo suscrito")
    share_flash(request, success=_("Notifications are on for this device."))
    return _settings(request)


@login_required
@require_POST
@json_format_required
def push_unsubscribe(request):
    endpoint, _p256dh, _auth = _push_body(request)
    deleted, _rows = PushSubscription.objects.filter(owner=request.user, endpoint=endpoint).delete()
    log_ok("push", "unsubscribe", request.user, "dispositivo dado de baja", deleted=deleted)
    share_flash(request, success=_("Notifications are off for this device."))
    return _settings(request)


@login_required
@require_POST
def push_test(request):
    """«Enviar prueba»: un aviso a todos los dispositivos de la persona."""
    with translation.override(request.user.language):
        payload = {
            "title": "DocVault",
            "body": _("Notifications work on this device."),
            "url": reverse("reminders"),
        }
    sent = push.send(request.user, payload) if push.configured() else 0
    log_ok("push", "test", request.user, "aviso de prueba", devices=sent)
    if sent:
        share_flash(request, success=_("Test notification sent."))
    else:
        share_flash(request, error=_("There is no device with notifications turned on."))
    return _settings(request)
