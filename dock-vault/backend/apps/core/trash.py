"""Papelera (spec 04): documentos y notas borrados, que se pueden restaurar durante 30 días.

Pasados `TRASH_RETENTION_DAYS` días se eliminan para siempre (con sus archivos): lo hace `manage.py purge_trash`
(cron diario en producción) y, por si el cron no corre, también la propia página al abrirse.
"""

import math
import os
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import ngettext
from django.views.decorators.http import require_http_methods, require_POST

from apps.core.bulk import read_ids, read_json
from apps.core.decorators import json_format_required
from apps.core.logs import log_ok, log_rejected
from apps.core.navigation import back_to
from apps.core.storage import delete_files_on_commit
from apps.documents.models import Document
from apps.notes.models import Note
from apps.users import activity
from utils.inertia_compat import render_inertia, share_flash

KINDS = {"document": Document, "note": Note}


def undo_payload(kind, objs):
    """Lo que el botón «Deshacer» del aviso manda a `POST /trash/bulk` para devolver estos elementos."""
    return {"items": [{"kind": kind, "id": str(obj.pk)} for obj in objs]}


SHOWN = 200  # una papelera de 30 días rara vez tiene más; si pasa, se ven las 200 más recientes


def move_to_trash(obj):
    obj.deleted_at = timezone.now()
    obj.save(update_fields=["deleted_at"])


def destroy(obj):
    """Borrado definitivo: el registro y (documentos) todos sus archivos, cuando la transacción se confirma."""
    if isinstance(obj, Document):
        delete_files_on_commit(obj.file, obj.thumbnail, obj.preview, obj.back)
    obj.delete()


def purge_expired(user=None, now=None):
    """Elimina para siempre lo que lleva más de 30 días en la papelera. Devuelve cuántos elementos borró."""
    limit = (now or timezone.now()) - timedelta(days=settings.TRASH_RETENTION_DAYS)
    count = 0
    for model in KINDS.values():
        qs = model.all_objects.filter(deleted_at__lt=limit)
        if user is not None:
            qs = qs.filter(owner=user)
        for obj in qs:
            destroy(obj)
            count += 1
    return count


def _purge_at(obj):
    return obj.deleted_at + timedelta(days=settings.TRASH_RETENTION_DAYS)


def serialize(obj, now):
    days_left = max(
        0, math.ceil((_purge_at(obj) - now).total_seconds() / 86400)
    )  # recién borrado: 30
    if isinstance(obj, Document):
        extension = os.path.splitext(obj.original_filename or obj.file.name)[1].lstrip(".").upper()
        detail = " · ".join(part for part in (extension, obj.category.display_name) if part)
        title, kind = obj.name, "document"
    else:
        detail = (
            (obj.content or "").strip().splitlines()[0][:120] if (obj.content or "").strip() else ""
        )
        title, kind = obj.title, "note"
    return {
        "id": str(obj.pk),
        "kind": kind,
        "title": title,
        "detail": detail,
        "deleted_at": obj.deleted_at.isoformat(),
        "purge_at": _purge_at(obj).isoformat(),
        "days_left": days_left,
    }


def _trashed(user):
    docs = list(
        Document.all_objects.trashed().filter(owner=user).select_related("category")[:SHOWN]
    )
    notes = list(Note.all_objects.trashed().filter(owner=user)[:SHOWN])
    return sorted(docs + notes, key=lambda o: o.deleted_at, reverse=True)[:SHOWN]


@login_required
@require_http_methods(["GET", "DELETE"])
def trash_page(request):
    if request.method == "DELETE":
        return empty(request)
    purged = purge_expired(user=request.user)
    if purged:
        log_ok(
            "trash",
            "purge",
            request.user,
            "elementos vencidos eliminados al abrir la papelera",
            count=purged,
        )
    now = timezone.now()
    items = [serialize(obj, now) for obj in _trashed(request.user)]
    return render_inertia(
        request, "Trash/Index", {"items": items, "retention_days": settings.TRASH_RETENTION_DAYS}
    )


def _trashed_or_404(request, kind, pk, action):
    model = KINDS.get(kind)
    obj = model.all_objects.trashed().filter(owner=request.user, pk=pk).first() if model else None
    if obj is None:
        log_rejected("trash", action, request.user, "no está en la papelera o es de otro usuario", causa="not_found", kind=kind, id=pk)  # fmt: skip
        raise Http404
    return obj


@login_required
@require_POST
def restore(request, kind, pk):
    obj = _trashed_or_404(request, kind, pk, "restore")
    obj.deleted_at = None
    obj.save(update_fields=["deleted_at"])
    log_ok("trash", "restore", request.user, "restaurado de la papelera", kind=kind, id=pk)
    activity.record(request, f"{kind}_restored", obj)
    share_flash(
        request,
        success=_("Document restored.") if kind == "document" else _("Note restored."),
    )
    return redirect("trash")


@login_required
@require_http_methods(["DELETE"])
def delete_forever(request, kind, pk):
    obj = _trashed_or_404(request, kind, pk, "delete")
    activity.record(request, f"{kind}_purged", obj)
    destroy(obj)
    log_ok("trash", "delete", request.user, "eliminado para siempre", kind=kind, id=pk)
    share_flash(request, success=_("Permanently deleted."))
    return redirect("trash")


def empty(request):
    count = 0
    for model in KINDS.values():
        for obj in model.all_objects.trashed().filter(owner=request.user):
            destroy(obj)
            count += 1
    log_ok("trash", "empty", request.user, "papelera vaciada", count=count)
    if count:
        activity.record(request, "trash_emptied")
    share_flash(
        request,
        success=ngettext(
            "%(count)s item permanently deleted.", "%(count)s items permanently deleted.", count
        )
        % {"count": count},
    )
    return redirect("trash")


@login_required
@require_POST
@json_format_required
def bulk(request):
    """Restaurar o eliminar para siempre varios elementos de la papelera (selección múltiple, spec 04).
    JSON `{action: "restore" | "delete", items: [{kind, id}, …]}`; lo ajeno o que no está en la papelera se ignora."""
    data = read_json(request)
    action = data.get("action")
    if action not in ("restore", "delete"):
        log_rejected("trash", "bulk", request.user, "acción desconocida", causa="bad_action")
        raise Http404
    wanted = {}
    for item in data.get("items") if isinstance(data.get("items"), list) else []:
        kind = item.get("kind") if isinstance(item, dict) else None
        if kind in KINDS:
            wanted.setdefault(kind, []).append(item.get("id"))
    count = 0
    for kind, raw_ids in wanted.items():
        for obj in (
            KINDS[kind].all_objects.trashed().filter(owner=request.user, pk__in=read_ids(raw_ids))
        ):
            if action == "restore":
                obj.deleted_at = None
                obj.save(update_fields=["deleted_at"])
                activity.record(request, f"{kind}_restored", obj)
            else:
                activity.record(request, f"{kind}_purged", obj)
                destroy(obj)
            count += 1
    log_ok("trash", f"bulk-{action}", request.user, "selección procesada", count=count)
    if action == "restore":
        message = ngettext("%(count)s item restored.", "%(count)s items restored.", count)
    else:
        message = ngettext(
            "%(count)s item permanently deleted.", "%(count)s items permanently deleted.", count
        )
    share_flash(request, success=message % {"count": count})
    # vuelve a donde se pidió (la papelera o, con «Deshacer», la lista de la que se acababa de borrar)
    return redirect(back_to(request, reverse("trash")))
