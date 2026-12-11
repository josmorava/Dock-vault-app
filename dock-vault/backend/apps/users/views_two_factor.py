"""Verificación en dos pasos: el código al iniciar sesión y el alta, la baja y los códigos de respaldo en Ajustes."""

import time

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.utils.translation import gettext as _
from django.utils.translation import ngettext
from django.views.decorators.http import require_http_methods, require_POST
from marshmallow import ValidationError

from apps.core import ratelimit
from apps.core.decorators import json_format_required
from apps.core.logs import log_ok, log_rejected
from apps.core.schemas import flatten_errors
from utils.inertia_compat import render_inertia, share_flash

from . import activity, security, serializers, two_factor
from .models import User
from .views import PENDING_TWO_FACTOR, _fail, _settings, complete_login

FORM = "two_factor."


def _pending(request):
    """Quién está a medio inicio de sesión (y la cuenta), o `None` si no hay nada pendiente o caducó."""
    data = request.session.get(PENDING_TWO_FACTOR)
    if not isinstance(data, dict):
        return None, None
    if time.time() - data.get("at", 0) > settings.TWO_FACTOR_PENDING_SECONDS:
        request.session.pop(PENDING_TWO_FACTOR, None)
        return None, None
    user = User.objects.filter(pk=data.get("uid"), is_active=True, totp_enabled=True).first()
    if user is None:
        request.session.pop(PENDING_TWO_FACTOR, None)
        return None, None
    return data, user


@require_http_methods(["GET", "POST"])
@json_format_required
def challenge(request):
    data, user = _pending(request)
    if user is None:
        share_flash(request, error=_("Your sign-in expired. Enter your email and password again."))
        return redirect("login")
    if request.method == "GET":
        return render_inertia(
            request,
            "Auth/TwoFactor",
            {
                "email": security.mask_email(user.email),
                "trust_days": settings.TWO_FACTOR_TRUST_DAYS,
            },
        )

    try:
        form = serializers.TwoFactorChallengeSchema().loads(request.body)
    except ValidationError as err:
        return _fail(request, "two_factor", flatten_errors(err))
    if not ratelimit.hit(f"2fa:{user.pk}", settings.TWO_FACTOR_MAX_PER_QUARTER, 900):
        request.session.pop(PENDING_TWO_FACTOR, None)
        log_rejected("users", "2fa", user, "demasiados intentos")
        return _fail(
            request, "login", {}, _("Too many attempts. Wait a few minutes and sign in again.")
        )
    valid, recovery = two_factor.check_any(user, form["code"])
    if not valid:
        activity.record(request, "two_factor_failed", user=user)
        log_rejected("users", "2fa", user, "código incorrecto")
        data["fails"] = data.get("fails", 0) + 1
        if data["fails"] >= settings.TWO_FACTOR_MAX_FAILS:
            request.session.pop(PENDING_TWO_FACTOR, None)
            return _fail(request, "login", {}, _("Too many wrong codes. Sign in again."))
        request.session[PENDING_TWO_FACTOR] = data
        return _fail(request, "two_factor", {"code": _("That code is not valid.")})

    request.session.pop(PENDING_TWO_FACTOR, None)
    response = complete_login(request, user, data["next"], data.get("lang", ""))
    if recovery:
        left = two_factor.recovery_left(user)
        activity.record(request, "recovery_code_used", user=user)
        share_flash(
            request,
            success=ngettext(
                "Recovery code used. You have %(count)s left.",
                "Recovery code used. You have %(count)s left.",
                left,
            )
            % {"count": left},
        )
    if form["remember"]:
        two_factor.trust_browser(response, user)
    log_ok("users", "2fa", user, "segundo paso correcto", recovery=recovery)
    return response


@login_required
@require_POST
def setup_start(request):
    if request.user.totp_enabled:
        share_flash(request, error=_("Two-step verification is already on."))
        return _settings(request)
    request.session[two_factor.SETUP_KEY] = two_factor.seal(two_factor.new_secret())
    return _settings(request)


@login_required
@require_http_methods(["DELETE"])
def setup_cancel(request):
    request.session.pop(two_factor.SETUP_KEY, None)
    return _settings(request)


@login_required
@require_POST
@json_format_required
def setup_confirm(request):
    user = request.user
    try:
        form = serializers.TwoFactorCodeSchema().loads(request.body)
    except ValidationError as err:
        return _fail(request, "settings", flatten_errors(err, FORM))
    secret = two_factor.unseal(request.session.get(two_factor.SETUP_KEY, ""))
    if user.totp_enabled or not secret:
        share_flash(request, error=_("Start the setup again."))
        return _settings(request)
    step = two_factor.matching_step(secret, form["code"])
    if step is None:
        return _fail(request, "settings", {f"{FORM}code": _("That code is not valid.")})
    request.session[two_factor.CODES_KEY] = two_factor.enable(user, secret, step)
    request.session.pop(two_factor.SETUP_KEY, None)
    activity.record(request, "two_factor_enabled")
    log_ok("users", "2fa", user, "verificación en dos pasos activada")
    share_flash(request, success=_("Two-step verification is on."))
    return _settings(request)


@login_required
@require_POST
@json_format_required
def disable(request):
    user = request.user
    try:
        form = serializers.TwoFactorDisableSchema().loads(request.body)
    except ValidationError as err:
        return _fail(request, "settings", flatten_errors(err, FORM))
    if not user.check_password(form["password"]):
        return _fail(request, "settings", {f"{FORM}password": _("Current password is incorrect.")})
    if not ratelimit.hit(f"2fa:{user.pk}", settings.TWO_FACTOR_MAX_PER_QUARTER, 900):
        return _fail(request, "settings", {f"{FORM}code": _("Too many attempts. Try again later.")})
    if not two_factor.check_any(user, form["code"])[0]:
        activity.record(request, "two_factor_failed")
        return _fail(request, "settings", {f"{FORM}code": _("That code is not valid.")})
    two_factor.disable(user)
    activity.record(request, "two_factor_disabled")
    log_ok("users", "2fa", user, "verificación en dos pasos desactivada")
    share_flash(request, success=_("Two-step verification is off."))
    return _settings(request)


@login_required
@require_POST
@json_format_required
def renew_recovery(request):
    user = request.user
    try:
        form = serializers.TwoFactorPasswordSchema().loads(request.body)
    except ValidationError as err:
        return _fail(request, "settings", flatten_errors(err, FORM))
    if not user.totp_enabled:
        return _settings(request)
    if not user.check_password(form["password"]):
        return _fail(request, "settings", {f"{FORM}password": _("Current password is incorrect.")})
    request.session[two_factor.CODES_KEY] = two_factor.generate_recovery_codes(user)
    activity.record(request, "recovery_codes_renewed")
    share_flash(request, success=_("New recovery codes created. The old ones no longer work."))
    return _settings(request)
