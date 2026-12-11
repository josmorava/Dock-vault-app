"""Páginas y acciones de la cuenta ligadas a correos: confirmar el correo, cambiarlo, avisos de dispositivo nuevo y
páginas legales. Las que se abren desde un enlace del correo no exigen sesión."""

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.decorators.http import require_http_methods
from marshmallow import ValidationError

from apps.core.decorators import json_format_required
from apps.core.logs import log_ok, log_rejected
from apps.core.navigation import back_to
from apps.core.schemas import flatten_errors
from utils.inertia_compat import render_inertia, share_flash

from . import activity, devices, password_reset, security, serializers


def _result(request, *, ok, title, message, cta_label="", cta_href=""):
    return render_inertia(
        request,
        "Auth/LinkResult",
        {
            "ok": ok,
            "title": title,
            "message": message,
            "cta_label": cta_label,
            "cta_href": cta_href,
        },
    )


# ── Páginas legales (públicas) ───────────────────────────────────────────────────────────


@require_http_methods(["GET"])
def terms_page(request):
    return render_inertia(
        request,
        "Legal/Page",
        {
            "doc": "terms",
            "version": settings.TERMS_VERSION,
            "contact": settings.LEGAL_CONTACT_EMAIL,
        },
    )


@require_http_methods(["GET"])
def privacy_page(request):
    return render_inertia(
        request,
        "Legal/Page",
        {
            "doc": "privacy",
            "version": settings.TERMS_VERSION,
            "contact": settings.LEGAL_CONTACT_EMAIL,
        },
    )


# ── Confirmar el correo de una cuenta nueva ──────────────────────────────────────────────


@login_required
@require_http_methods(["GET", "POST"])
@json_format_required
def verify_email(request):
    """«Confirma tu correo»: dónde se queda quien se registró hasta abrir el enlace. Permite reenviarlo (con límite)."""
    user = request.user
    if user.email_verified:
        return redirect("documents:index")
    if request.method == "POST":
        if not security.can_resend_verification(user):
            log_rejected("users", "verify-resend", user, "demasiados reenvíos", causa="rate_limit")
            share_flash(request, error=_("Too many requests. Try again in a while."))
        elif security.send_verification(request, user):
            share_flash(request, success=_("We sent you a new link."))
        else:
            share_flash(request, error=_("We could not send the email. Try again later."))
        return redirect("verify_email")
    return render_inertia(request, "Auth/VerifyEmail", {"email": user.email})


@require_http_methods(["GET"])
def verify_email_confirm(request, token):
    user, changed = security.confirm_verification(token)
    if user is None:
        log_rejected(
            "users", "verify-email", None, "enlace no válido o caducado", causa="bad_token"
        )
        return _result(
            request,
            ok=False,
            title=_("This link is no longer valid"),
            message=_("It may have expired. Sign in and ask for a new confirmation link."),
            cta_label=_("Sign in"),
            cta_href=reverse("login"),
        )
    activity.record(request, "email_confirmed", user=user)
    log_ok("users", "verify-email", user, "correo confirmado")
    if changed:
        security.send_welcome(request, user)
    share_flash(request, success=_("Email confirmed. Welcome to DocVault."))
    return redirect("documents:index" if request.user == user else "login")


# ── Cambiar el correo con confirmación ───────────────────────────────────────────────────


@require_http_methods(["GET"])
def email_change_confirm(request, token):
    user = security.confirm_email_change(token, request)
    if user is None:
        log_rejected(
            "users", "email-change", None, "enlace no válido o caducado", causa="bad_token"
        )
        return _result(
            request,
            ok=False,
            title=_("This link is no longer valid"),
            message=_(
                "It may have expired or already been used. Ask for the change again from Settings."
            ),
            cta_label=_("Open settings"),
            cta_href=reverse("settings"),
        )
    activity.record(request, "email_changed", user=user)
    return _result(
        request,
        ok=True,
        title=_("Email updated"),
        message=_("Your new email is confirmed. Sign in again with it on every device."),
        cta_label=_("Sign in"),
        cta_href=reverse("login"),
    )


@login_required
@require_http_methods(["DELETE"])
def email_change_cancel(request):
    request.user.pending_email = ""
    request.user.save(update_fields=["pending_email"])
    share_flash(request, success=_("Email change cancelled."))
    return redirect(f"{reverse('settings')}?tab=security")


# ── Aviso de dispositivo nuevo ───────────────────────────────────────────────────────────


@require_http_methods(["GET", "POST"])
def device_alert(request, mode, token):
    """Página del botón «No fui yo» / «Sí, fui yo» del correo. No exige sesión (quien lo pulsa puede no estar dentro);
    la acción solo pide confirmarla con un botón, para que un escáner de enlaces no la dispare. «No fui yo» solo puede
    **quitar** acceso, nunca darlo."""
    if mode not in ("not-me", "yes-me"):
        return redirect("login")
    found = security.read_alert(token)
    if request.method == "GET":
        device = devices.describe_device(found[1].user_agent) if found and found[1] else ""
        return render_inertia(
            request,
            "Auth/DeviceAlert",
            {"mode": mode, "valid": found is not None, "device": device},
        )
    if found is None:
        log_rejected(
            "users", "device-alert", None, "enlace no válido o caducado", causa="bad_token"
        )
        return redirect(request.path)
    user, device = found
    if mode == "yes-me":
        if device:
            device.trusted = True
            device.save(update_fields=["trusted"])
        activity.record(request, "device_confirmed", user=user)
        return redirect(reverse("security_done", args=["trusted"]))
    devices.sign_out(user, list(user.devices.all()))
    if device:
        device.delete()
    user.set_unusable_password()  # la contraseña actual deja de valer; se elige otra con el enlace de abajo
    user.save(update_fields=["password"])
    activity.record(request, "device_not_me", user=user)
    log_ok("users", "device-alert", user, "«No fui yo»: sesiones cerradas y contraseña invalidada")
    try:
        password_reset.send_reset_email(request, user)
    except Exception:
        log_rejected("users", "device-alert", user, "no se pudo enviar el enlace", causa="smtp")
    return redirect(reverse("security_done", args=["secured"]))


@require_http_methods(["GET"])
def security_done(request, kind):
    if kind == "secured":
        return _result(
            request,
            ok=True,
            title=_("Your account is protected"),
            message=_(
                "We signed out every device and disabled your password. We just sent you a link to choose a new one."
            ),
            cta_label=_("Sign in"),
            cta_href=reverse("login"),
        )
    return _result(
        request,
        ok=True,
        title=_("Thanks for confirming"),
        message=_("We will not ask about this device again."),
        cta_label=_("Open DocVault"),
        cta_href=reverse("documents:index"),
    )


@login_required
@require_http_methods(["PUT"])
@json_format_required
def update_alerts(request):
    try:
        data = serializers.AlertsSchema().loads(request.body)
    except ValidationError as err:
        share_flash(request, error=_("Please fix the errors below."), errors=flatten_errors(err))
        return redirect(f"{reverse('settings')}?tab=security")
    changed = [f for f in ("notify_new_device", "notify_expiry_email") if f in data]
    for field in changed:
        setattr(request.user, field, data[field])
    if changed:
        request.user.save(update_fields=changed)
    share_flash(request, success=_("Saved."))
    return redirect(back_to(request, f"{reverse('settings')}?tab=security", same_page=True))
