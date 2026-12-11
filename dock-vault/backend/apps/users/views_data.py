"""Tus datos: descargar una copia completa y eliminar la cuenta (con 14 días de gracia)."""

from django.conf import settings
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.http import StreamingHttpResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.decorators.http import require_GET, require_POST
from marshmallow import ValidationError

from apps.core import ratelimit
from apps.core.decorators import json_format_required
from apps.core.logs import log_ok, log_rejected
from apps.core.schemas import flatten_errors
from utils.inertia_compat import share_flash

from . import accounts, activity, data_export, devices, serializers

SECURITY = "?tab=security"


@login_required
@require_GET
def export_data(request):
    user = request.user
    if not ratelimit.hit(f"export:{user.pk}", settings.EXPORT_MAX_PER_HOUR, 3600):
        log_rejected("users", "export", user, "demasiadas descargas", causa="rate_limit")
        share_flash(request, error=_("You can download one copy per hour. Try again later."))
        return redirect(reverse("settings") + SECURITY)
    activity.record(request, "data_exported")
    log_ok("users", "export", user, "copia de datos iniciada")
    response = StreamingHttpResponse(data_export.stream(user), content_type="application/zip")
    response["Content-Disposition"] = f'attachment; filename="{data_export.filename_stamp()}"'
    response["Cache-Control"] = "private, no-store"
    response["X-Accel-Buffering"] = "no"
    return response


@login_required
@require_POST
@json_format_required
def delete_account(request):
    """Programa la eliminación a 14 días: pide la contraseña, cierra todas las sesiones y avisa por correo. Si la
    persona vuelve a entrar antes del plazo, se cancela."""
    user = request.user
    try:
        data = serializers.DeleteAccountSchema().loads(request.body)
    except ValidationError as err:
        share_flash(
            request, error=_("Please fix the errors below."), errors=flatten_errors(err, "delete.")
        )
        return redirect(reverse("settings") + SECURITY)
    if not user.check_password(data["password"]):
        share_flash(
            request,
            error=_("Please fix the errors below."),
            errors={"delete.password": _("Current password is incorrect.")},
        )
        return redirect(reverse("settings") + SECURITY)
    if accounts.is_last_admin(user):
        share_flash(
            request,
            error=_("You are the only administrator: make someone else an administrator first."),
        )
        return redirect(reverse("settings") + SECURITY)
    accounts.schedule_deletion(user)
    activity.record(request, "deletion_requested")
    log_ok(
        "users", "deletion", user, "eliminación programada", fecha=user.deletion_scheduled_at.date()
    )
    accounts.send_scheduled_notice(request, user)
    devices.sign_out(user, list(user.devices.all()))
    logout(request)
    share_flash(
        request,
        success=_(
            "Your account will be deleted in %(days)s days. Sign in before then to cancel it."
        )
        % {"days": settings.ACCOUNT_DELETION_GRACE_DAYS},
    )
    return redirect("login")
