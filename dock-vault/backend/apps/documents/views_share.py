"""Compartir con enlace temporal: el dueño crea y revoca; quien recibe el enlace (sin cuenta) ve el documento en una
página sencilla y puede descargarlo. Es una excepción consciente a «los archivos solo se sirven con sesión»: aquí el token hace de credencial."""

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.middleware.csrf import get_token
from django.shortcuts import redirect
from django.utils import timezone
from django.utils.http import content_disposition_header
from django.utils.translation import gettext as _
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from marshmallow import ValidationError, fields, validate

from apps.core import ratelimit
from apps.core.decorators import json_format_required
from apps.core.logs import log_ok, log_rejected
from apps.core.schemas import BaseSchema, flatten_errors
from apps.users import activity
from utils.inertia_compat import render_inertia, share_flash

from . import sharing
from .models import ShareLink
from .serializers import extension_of, preview_kind
from .views import _detail_url, _owned_or_404, download_filename

SESSION_KEY = "new_share_url"
ATTEMPTS_PER_10_MIN = 20


class ShareSchema(BaseSchema):
    expires = fields.Str(required=True, validate=validate.OneOf(list(sharing.DURATIONS)))
    max_downloads = fields.Int(load_default=0, validate=validate.OneOf(sharing.DOWNLOAD_CHOICES))
    password = fields.Str(load_default="", validate=validate.Length(max=128))


class UnlockSchema(BaseSchema):
    password = fields.Str(load_default="")


def _harden(response):
    """Una página con un token en la URL no debe indexarse, guardarse ni filtrar la dirección."""
    response["X-Robots-Tag"] = "noindex, nofollow, noarchive"
    response["Cache-Control"] = "no-store"
    response["Referrer-Policy"] = "no-referrer"
    return response


# ── Dueño ────────────────────────────────────────────────────────────────────────────────


@login_required
@require_POST
@json_format_required
def create_share(request, pk):
    doc = _owned_or_404(request, pk, "share")
    try:
        data = ShareSchema().loads(request.body)
    except ValidationError as err:
        share_flash(
            request, error=_("Please fix the errors below."), errors=flatten_errors(err, "share.")
        )
        return redirect(_detail_url(pk))
    link, token = sharing.create(doc, data["expires"], data["max_downloads"], data["password"])
    request.session[SESSION_KEY] = {"id": str(link.pk), "path": f"/s/{token}"}
    activity.record(request, "share_created", doc)
    log_ok(
        "documents",
        "share-create",
        request.user,
        "enlace temporal creado",
        doc_id=doc.id,
        expira=data["expires"],
    )
    return redirect(_detail_url(pk))


@login_required
@require_http_methods(["DELETE"])
def revoke_share(request, pk, share_id):
    doc = _owned_or_404(request, pk, "share")
    link = ShareLink.objects.filter(pk=share_id, document=doc).first()
    if link is None:
        raise Http404
    link.revoked_at = timezone.now()
    link.save(update_fields=["revoked_at"])
    activity.record(request, "share_revoked", doc)
    log_ok("documents", "share-revoke", request.user, "enlace temporal revocado", doc_id=doc.id)
    share_flash(request, success=_("Link revoked."))
    return redirect(_detail_url(pk))


# ── Quien recibe el enlace ───────────────────────────────────────────────────────────────


def _usable_or_404(request, token):
    """El enlace y su documento si todavía valen y (con contraseña) ya se desbloquearon; si no, 404."""
    link = sharing.find(token)
    if not sharing.usable(link) or not sharing.is_open(link, request.COOKIES.get(sharing.COOKIE)):
        raise Http404
    return link, sharing.document_of(link)


@require_GET
def share_page(request, token):
    get_token(request)  # asegura la cookie CSRF para el envío de la contraseña
    link = sharing.find(token)
    if not sharing.usable(link):
        return _harden(render_inertia(request, "Share/Show", {"available": False}))
    doc = sharing.document_of(link)
    unlocked = sharing.is_open(link, request.COOKIES.get(sharing.COOKIE))
    props = {
        "available": True,
        "name": doc.name,
        "extension": extension_of(doc),
        "size": doc.file_size,
        "has_password": bool(link.password_hash),
        "locked": not unlocked,
        "expires_at": link.expires_at.isoformat(),
    }
    if unlocked:
        kind = preview_kind(doc)
        props.update({"preview": kind, "has_back": kind == "image" and bool(doc.back)})
        log_ok("documents", "share-open", None, "enlace abierto", doc_id=doc.id, preview=kind)
    return _harden(render_inertia(request, "Share/Show", props))


@require_POST
@json_format_required
def share_unlock(request, token):
    ip = activity.client_ip(request)
    page = f"/s/{token}"
    if not ratelimit.hit(f"share:{ip}", ATTEMPTS_PER_10_MIN, 600):
        log_rejected(
            "documents", "share-open", None, "demasiados intentos", causa="rate_limit", ip=ip
        )
        share_flash(request, error=_("Too many attempts. Try again in a while."))
        return _harden(redirect(page))
    link = sharing.find(token)
    if not sharing.usable(link):
        return redirect(page)
    try:
        data = UnlockSchema().loads(request.body)
    except ValidationError:
        data = {"password": ""}
    if not sharing.password_ok(link, data["password"]):
        log_rejected(
            "documents", "share-open", None, "contraseña incorrecta", causa="bad_password", ip=ip
        )
        share_flash(
            request,
            error=_("Please fix the errors below."),
            errors={"share.password": _("Wrong password.")},
        )
        return _harden(redirect(page))
    response = _harden(redirect(page))
    # La cookie solo viaja con este enlace y no la lee ningún script: así la imagen y el PDF se ven sin pedir la clave otra vez
    response.set_cookie(
        sharing.COOKIE,
        sharing.open_value(link),
        max_age=sharing.OPEN_SECONDS,
        path=page,
        httponly=True,
        samesite="Lax",
        secure=not settings.DEBUG,
    )
    return response


@require_GET
def share_view(request, token):
    """El documento en línea (imagen o PDF) dentro de la página del enlace. No cuenta como descarga."""
    _link, doc = _usable_or_404(request, token)
    kind = preview_kind(doc)
    if kind is None:
        raise Http404
    if doc.file_type in ("image/heic", "image/heif"):
        fieldfile, content_type = doc.preview, "image/jpeg"
    else:
        fieldfile, content_type = doc.file, doc.file_type
    response = FileResponse(fieldfile.open("rb"), content_type=content_type)
    response["Content-Disposition"] = content_disposition_header(False, download_filename(doc))
    # Se puede incrustar solo en la página del propio sitio (el PDF va en un <iframe>)
    response["X-Frame-Options"] = "SAMEORIGIN"
    response["X-Content-Type-Options"] = "nosniff"
    return _harden(response)


@require_GET
def share_back(request, token):
    """El reverso de una foto (en línea, o `?download=1` para bajarlo)."""
    _link, doc = _usable_or_404(request, token)
    if not doc.back:
        raise Http404
    download = request.GET.get("download") in ("1", "true")
    response = FileResponse(doc.back.open("rb"), content_type="image/jpeg")
    response["Content-Disposition"] = content_disposition_header(
        download, f"{download_filename(doc).rsplit('.', 1)[0]} ({_('back')}).jpg"
    )
    response["X-Content-Type-Options"] = "nosniff"
    return _harden(response)


@require_GET
def share_file(request, token):
    link, doc = _usable_or_404(request, token)
    if not sharing.consume(link):
        raise Http404
    activity.record(request, "share_used", doc, user=doc.owner)
    log_ok("documents", "share-download", None, "descarga con enlace temporal", doc_id=doc.id)
    response = FileResponse(
        doc.file.open("rb"), content_type=doc.file_type or "application/octet-stream"
    )
    response["Content-Disposition"] = content_disposition_header(True, download_filename(doc))
    response["X-Content-Type-Options"] = "nosniff"
    return _harden(response)
