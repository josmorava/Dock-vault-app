"""Panel del administrador: resumen, cuentas y actividad global. Un administrador gestiona cuentas, pero **no** lee
documentos ni notas ajenos."""

import io
from math import ceil

from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from marshmallow import ValidationError, fields

from apps.core.decorators import admin_required, json_format_required
from apps.core.logs import log_ok
from apps.core.schemas import BaseSchema, flatten_errors
from utils.inertia_compat import render_inertia, share_flash

from . import accounts as account_jobs
from . import activity, admin_panel, devices, signup, two_factor
from .models import User


class RoleSchema(BaseSchema):
    is_admin = fields.Bool(required=True)


class SuspendSchema(BaseSchema):
    suspended = fields.Bool(required=True)


def _back(request):
    return redirect(request.META.get("HTTP_REFERER") or reverse("admin_panel"))


def _target(request, pk) -> User:
    user = User.objects.filter(pk=pk).first()
    if user is None:
        raise Http404
    return user


@login_required
@admin_required
@require_GET
def overview(request):
    try:
        page = int(request.GET.get("page", 1))
    except ValueError:
        page = 1
    query = (request.GET.get("q") or "").strip()
    rows, total = admin_panel.accounts(query, page)
    recent = admin_panel.filter_activity({}).order_by("-created_at", "-id")[:8]
    return render_inertia(
        request,
        "Admin/Index",
        {
            "stats": admin_panel.overview(),
            "accounts": [admin_panel.serialize_account(u, request.user) for u in rows],
            "accounts_total": total,
            "accounts_page": page,
            "accounts_pages": max(1, ceil(total / admin_panel.PAGE_SIZE)),
            "accounts_query": query,
            "recent": [admin_panel.serialize_entry(e) for e in recent],
            "signup": signup.state(),
        },
    )


@login_required
@admin_required
@require_GET
def activity_page(request):
    qs = admin_panel.filter_activity(request.GET)
    total = qs.count()
    try:
        page = max(1, int(request.GET.get("page", 1)))
    except ValueError:
        page = 1
    start = (page - 1) * admin_panel.PAGE_SIZE
    rows = qs.order_by("-created_at", "-id")[start : start + admin_panel.PAGE_SIZE]
    return render_inertia(
        request,
        "Admin/Activity",
        {
            "rows": [admin_panel.serialize_entry(e) for e in rows],
            "total": total,
            "page": page,
            "pages": max(1, ceil(total / admin_panel.PAGE_SIZE)),
            "filters": {
                key: request.GET.get(key, "")
                for key in ("user", "action", "status", "from", "to", "q")
            },
            "actions": admin_panel.action_choices(),
            "users": [
                {"id": str(u.pk), "label": u.name or u.email}
                for u in User.objects.order_by("email").only("id", "name", "email")
            ],
        },
    )


@login_required
@admin_required
@require_GET
def activity_csv(request):
    out = io.StringIO()
    admin_panel.write_csv(
        out, admin_panel.filter_activity(request.GET).order_by("-created_at", "-id")
    )
    activity.record(request, "activity_exported")
    response = HttpResponse("﻿" + out.getvalue(), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="docvault-activity.csv"'
    response["Cache-Control"] = "private, no-store"
    return response


# ── Acciones sobre una cuenta ────────────────────────────────────────────────────────────


@login_required
@admin_required
@require_http_methods(["PUT"])
@json_format_required
def set_suspended(request, pk):
    target = _target(request, pk)
    try:
        suspended = SuspendSchema().loads(request.body)["suspended"]
    except ValidationError as err:
        share_flash(request, error=_("Please fix the errors below."), errors=flatten_errors(err))
        return _back(request)
    if target.pk == request.user.pk:
        share_flash(request, error=_("You cannot suspend your own account."))
        return _back(request)
    if suspended and account_jobs.is_last_admin(target):
        share_flash(request, error=_("You cannot suspend the only administrator."))
        return _back(request)
    target.is_active = not suspended
    target.save(update_fields=["is_active"])
    if suspended:
        devices.sign_out(target, list(target.devices.all()))
    activity.record(request, "user_suspended" if suspended else "user_reactivated", target)
    log_ok(
        "users",
        "admin-suspend",
        request.user,
        "cuenta suspendida" if suspended else "cuenta reactivada",
        target=target.email,
    )
    share_flash(
        request, success=_("Account suspended.") if suspended else _("Account reactivated.")
    )
    return _back(request)


@login_required
@admin_required
@require_http_methods(["PUT"])
@json_format_required
def set_role(request, pk):
    target = _target(request, pk)
    try:
        make_admin = RoleSchema().loads(request.body)["is_admin"]
    except ValidationError as err:
        share_flash(request, error=_("Please fix the errors below."), errors=flatten_errors(err))
        return _back(request)
    if not make_admin and account_jobs.is_last_admin(target):
        share_flash(request, error=_("There must be at least one administrator."))
        return _back(request)
    target.is_admin = make_admin
    target.save(update_fields=["is_admin"])
    activity.record(request, "user_role_changed", target)
    log_ok(
        "users", "admin-role", request.user, "rol cambiado", target=target.email, admin=make_admin
    )
    share_flash(request, success=_("Role updated."))
    return _back(request)


@login_required
@admin_required
@require_POST
def sign_out_everywhere(request, pk):
    target = _target(request, pk)
    closed = devices.sign_out(target, list(target.devices.all()))
    activity.record(request, "user_signed_out", target)
    log_ok(
        "users",
        "admin-signout",
        request.user,
        "sesiones cerradas",
        target=target.email,
        sessions=closed,
    )
    share_flash(request, success=_("Signed out of all their devices."))
    return _back(request)


@login_required
@admin_required
@require_http_methods(["POST", "DELETE"])
def schedule_removal(request, pk):
    """POST: programa la eliminación de la cuenta (14 días de gracia, como cuando la pide su dueño) · DELETE: la cancela."""
    target = _target(request, pk)
    if request.method == "DELETE":
        target.deletion_scheduled_at = None
        target.save(update_fields=["deletion_scheduled_at"])
        activity.record(request, "user_deletion_cancelled", target)
        share_flash(request, success=_("Deletion cancelled."))
        return _back(request)
    if target.pk == request.user.pk or account_jobs.is_last_admin(target):
        share_flash(request, error=_("You cannot delete this account."))
        return _back(request)
    account_jobs.schedule_deletion(target)
    devices.sign_out(target, list(target.devices.all()))
    account_jobs.send_scheduled_notice(request, target)
    activity.record(request, "user_deletion_scheduled", target)
    log_ok("users", "admin-delete", request.user, "eliminación programada", target=target.email)
    share_flash(request, success=_("Deletion scheduled in 14 days."))
    return _back(request)


@login_required
@admin_required
@require_POST
def reset_two_factor(request, pk):
    """Quita la verificación en dos pasos de una cuenta que perdió el móvil y los códigos de respaldo."""
    target = _target(request, pk)
    if not target.totp_enabled:
        return _back(request)
    two_factor.disable(target)
    devices.sign_out(target, list(target.devices.all()))
    activity.record(request, "user_two_factor_reset", target)
    log_ok("users", "admin-2fa", request.user, "dos pasos desactivados", target=target.email)
    share_flash(request, success=_("Two-step verification turned off for this account."))
    return _back(request)
