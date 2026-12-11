import json
import os
import re
import time
import uuid

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db.models import Count, F, Q
from django.http import FileResponse, Http404, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.http import content_disposition_header
from django.utils.translation import gettext as _
from django.utils.translation import ngettext
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from inertia import merge
from marshmallow import ValidationError

from apps.core.bulk import read_ids, read_json
from apps.core.collation import spanish_order
from apps.core.dates import soon_limit
from apps.core.decorators import json_format_required
from apps.core.logs import human_size, log_ok, log_rejected
from apps.core.navigation import back_to
from apps.core.pagination import page_window
from apps.core.schemas import flatten_errors
from apps.core.storage import (
    ALLOWED,
    PHOTO_KINDS,
    UploadError,
    safe_filename,
    validate_upload,
)
from apps.core.trash import move_to_trash, undo_payload
from apps.users import activity
from utils.inertia_compat import render_inertia, share_flash

from . import serializers, services, sharing
from .models import Document, Tag

PAGE_SIZE = 15
UPLOAD = "upload."  # prefijo de los errores del formulario de subida
EDIT = "edit."  # …del formulario de edición
REPLACE = "replace."  # …del reemplazo de archivo
BACK = "back."  # …del reverso (añadir o cambiar desde el detalle)


def validate_back(uploaded):
    """Valida el reverso: mismas reglas que cualquier archivo y, además, tiene que ser una foto."""
    validated = validate_upload(uploaded)
    if validated.kind not in PHOTO_KINDS:
        raise UploadError(
            "back_not_photo",
            _("The back side must be a photo (JPG, PNG or HEIC)."),
            type=validated.mime,
        )
    return validated


@login_required
@require_http_methods(["GET", "POST"])
def documents(request):
    if request.method == "POST":
        return create(request)
    return index(request)


# Por nombre, en orden alfabético español (sin mayúsculas ni tildes, «ñ» tras «n»): ver core/collation.py
SORT_NAME = spanish_order("name")
SORTS = {
    "recent": ("-created_at", "-id"),
    "name": (SORT_NAME, "id"),
    # los que vencen antes, primero; los que no tienen fecha, al final
    "expiration": (F("expiration_date").asc(nulls_last=True), SORT_NAME, "id"),
    # los más pesados primero
    "size": ("-file_size", SORT_NAME, "id"),
}
TRUE_VALUES = ("1", "true", "on")


def _uuid_or_empty(value):
    """Un UUID válido (como texto) o "": un identificador mal escrito en la URL se ignora, no da error."""
    try:
        return str(uuid.UUID(str(value)))
    except ValueError:
        return ""


def parse_filters(params):
    """Parámetros de la URL → filtros normalizados. Lo que no se entiende se ignora (nunca da error)."""
    sort = params.get("sort", "")
    return {
        "q": params.get("q", "").strip()[:100],
        "category": _uuid_or_empty(params.get("category")),
        "tag": _uuid_or_empty(params.get("tag")),
        "favorite": params.get("favorite") in TRUE_VALUES,
        "expiring": params.get("expiring") in TRUE_VALUES,
        "sort": sort if sort in SORTS else "recent",
    }


def filter_documents(qs, filters):
    """Aplica los filtros normalizados (ver `parse_filters`): búsqueda sin distinguir mayúsculas ni acentos
    (extensión `unaccent`), categoría, etiqueta, favoritos y «por vencer» (vence en ≤ 30 días o ya venció)."""
    if filters["q"]:
        query = filters["q"]
        qs = qs.filter(
            Q(name__unaccent__icontains=query)
            | Q(original_filename__unaccent__icontains=query)
            | Q(note__unaccent__icontains=query)
            | Q(tags__name__unaccent__icontains=query)
        )
    if filters["category"]:
        qs = qs.filter(category_id=filters["category"])
    if filters["tag"]:
        qs = qs.filter(tags__id=filters["tag"])
    if filters["favorite"]:
        qs = qs.filter(is_favorite=True)
    if filters["expiring"]:
        qs = qs.filter(expiration_date__lte=soon_limit())  # sin fecha (NULL) no entra
    return qs.distinct().order_by(*SORTS[filters["sort"]])


def _upload_limits():
    return {"max_mb": settings.MAX_UPLOAD_SIZE_MB, "extensions": sorted(ALLOWED)}


def _tags_with_counts(user):
    """Etiquetas del usuario con su número de documentos (para el filtro de la lista)."""
    tags = (
        Tag.objects.filter(owner=user)
        .annotate(count=Count("documents", filter=Q(documents__deleted_at__isnull=True)))
        .order_by(spanish_order("name"))
    )
    return [{"id": str(t.id), "name": t.name, "count": t.count} for t in tags]


def _tag_suggestions(user):
    return list(
        Tag.objects.filter(owner=user)
        .order_by(spanish_order("name"))
        .values_list("name", flat=True)
    )


def index(request):
    page, start, stop = page_window(request, PAGE_SIZE)
    qs = (
        Document.objects.filter(owner=request.user)
        .select_related("category")
        .prefetch_related("tags")
    )
    filters = parse_filters(request.GET)
    qs = filter_documents(qs, filters)
    total = qs.count()
    items = list(qs[start:stop])

    return render_inertia(
        request,
        "Documents/Index",
        {
            # merge: «Cargar más» añade estos 15 a los que ya se ven
            # (`match_on`: si entre dos cargas se añade un documento, uno repetido reemplaza al anterior)
            "documents": merge([serializers.serialize_document(d) for d in items], match_on="id"),
            "pagination": {
                "page": page,
                "page_size": PAGE_SIZE,
                "total": total,
                "has_next": page * PAGE_SIZE < total,
            },
            "filters": filters,
            "categories": serializers.category_options(request.user),
            "tags": _tags_with_counts(request.user),
            "upload_limits": _upload_limits(),
            "tag_suggestions": _tag_suggestions(request.user),
        },
    )


def _reject(request, action, causa, message, errors=None, *, to=None, **context):
    """Rechazo de una operación: la causa va al log (WARNING) y el motivo, junto al campo, al usuario."""
    log_rejected(
        "documents",
        action,
        request.user,
        "archivo rechazado" if action in ("upload", "replace") else "cambios rechazados",
        causa=causa,
        **context,
    )
    share_flash(request, error=message, errors=errors or {})
    return redirect(to or "documents:index")


def create(request):
    """Sube un documento. Cada resultado (éxito o rechazo con su causa) queda en el log de la consola."""
    started = time.monotonic()
    user = request.user
    uploaded = request.FILES.get("file")
    if uploaded is None:
        msg = _("Choose a file to upload.")
        return _reject(request, "upload", "no_file", msg, {f"{UPLOAD}file": msg})
    filename = uploaded.name

    try:
        validated = validate_upload(uploaded)
    except UploadError as exc:
        return _reject(
            request,
            "upload",
            exc.code,
            exc.message,
            {f"{UPLOAD}file": exc.message},
            archivo=filename,
            **exc.detail,
        )

    back = None
    back_file = request.FILES.get("back")
    if back_file is not None:
        try:
            if validated.kind not in PHOTO_KINDS:
                raise UploadError("back_needs_photo", _("Only photos can have a back side."))
            back = (back_file, validate_back(back_file))
        except UploadError as exc:
            return _reject(
                request, "upload", exc.code, exc.message, {f"{UPLOAD}back": exc.message},
                archivo=filename, reverso=back_file.name, **exc.detail,
            )  # fmt: skip

    try:
        data = serializers.DocumentSchema().load(serializers.clean_form(request.POST))
        data["tags"] = serializers.normalize_tag_names(data["tags"])
    except ValidationError as err:
        errors = flatten_errors(err, UPLOAD)
        return _reject(
            request,
            "upload",
            "invalid_form",
            _("Please fix the errors below."),
            errors,
            archivo=filename,
            campos=",".join(errors),
        )

    category = serializers.user_category(user, data["category"])
    if category is None:
        msg = _("Choose a valid category.")
        return _reject(
            request, "upload", "invalid_category", msg, {f"{UPLOAD}category": msg}, archivo=filename
        )

    try:
        doc = services.build_document(
            user,
            uploaded,
            validated,
            name=data["name"].strip(),
            category=category,
            tags=data["tags"],
            note=data["note"],
            expiration_date=data["expiration_date"],
            back=back,
        )
    except Exception:
        # build_document ya registró la traza con su causa
        share_flash(request, error=_("The document could not be saved. Please try again."))
        return redirect("documents:index")

    duplicate = (
        Document.objects.filter(owner=user, sha256=doc.sha256)
        .exclude(pk=doc.pk)
        .order_by("created_at")
        .first()
    )
    log_ok(
        "documents",
        "upload",
        user,
        "documento subido correctamente",
        doc_id=doc.id,
        name=doc.name,
        type=doc.file_type,
        size=human_size(doc.file_size),
        sha256=doc.sha256[:12],
        thumbnail=bool(doc.thumbnail),
        back=bool(doc.back),
        category=category.code or category.name,
        tags=len(data["tags"]),
        duplicate_of=duplicate.id if duplicate else None,
        ms=round((time.monotonic() - started) * 1000),
    )
    activity.record(request, "document_uploaded", doc)
    if duplicate:
        share_flash(
            request,
            success=_("Document uploaded. You already had this file as “%(name)s”.")
            % {"name": duplicate.name},
        )
    else:
        share_flash(request, success=_("Document uploaded."))
    return redirect("documents:index")


def _serve_private(fieldfile, *, content_type, filename, as_attachment):
    """Entrega un archivo solo a quien ya pasó las comprobaciones de la vista (dueño con sesión)."""
    if settings.USE_S3_STORAGE:
        disposition = content_disposition_header(as_attachment, filename)
        url = fieldfile.storage.url(
            fieldfile.name,
            parameters={
                "ResponseContentDisposition": disposition,
                "ResponseContentType": content_type,
            },
        )
        response = HttpResponseRedirect(url)
    else:
        response = FileResponse(fieldfile.open("rb"), content_type=content_type)
        response["Content-Disposition"] = content_disposition_header(as_attachment, filename)
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response


@login_required
def thumbnail(request, pk):
    doc = get_object_or_404(Document, pk=pk, owner=request.user)
    if not doc.thumbnail:
        raise Http404
    return _serve_private(
        doc.thumbnail, content_type="image/jpeg", filename="thumbnail.jpg", as_attachment=False
    )


def _owned_or_404(request, pk, action, *, with_tags=False):
    """El documento del usuario o 404. Uno ajeno responde igual que uno inexistente (no revela que existe),
    pero el intento queda en el log del servidor."""
    qs = Document.objects.select_related("category").filter(pk=pk, owner=request.user)
    if with_tags:
        qs = qs.prefetch_related("tags")
    doc = qs.first()
    if doc is None:
        log_rejected(
            "documents",
            action,
            request.user,
            "documento no encontrado o de otro usuario",
            causa="not_found",
            doc_id=pk,
        )
        raise Http404
    return doc


def download_filename(doc):
    """Nombre con el que se entrega el archivo: el original, sin rutas ni caracteres de control."""
    name = re.sub(r"[\x00-\x1f\x7f/\\]", "", doc.original_filename or "").strip()
    if name:
        return name
    return safe_filename(doc.name) + os.path.splitext(doc.file.name)[1]


def _send_download(request, doc):
    activity.record(request, "document_downloaded", doc)
    log_ok(
        "documents",
        "download",
        request.user,
        "archivo descargado",
        doc_id=doc.id,
        name=doc.name,
        type=doc.file_type,
        size=human_size(doc.file_size),
    )
    return _serve_private(
        doc.file,
        content_type=doc.file_type or "application/octet-stream",
        filename=download_filename(doc),
        as_attachment=True,
    )


@login_required
@require_http_methods(["GET", "PUT", "DELETE"])
def document(request, pk):
    """/documents/<id>/ : GET detalle · PUT editar · DELETE eliminar."""
    if request.method == "PUT":
        return update(request, pk)
    if request.method == "DELETE":
        return remove(request, pk)
    return detail(request, pk)


def detail(request, pk):
    doc = _owned_or_404(request, pk, "view", with_tags=True)
    return render_inertia(
        request,
        "Documents/Show",
        {
            "document": serializers.serialize_detail(doc),
            "shares": [sharing.serialize(link) for link in sharing.active_for(doc)],
            "new_share": request.session.pop("new_share_url", None),
            # lo que necesitan los formularios de editar y reemplazar
            "categories": serializers.category_options(request.user),
            "tag_suggestions": _tag_suggestions(request.user),
            "upload_limits": _upload_limits(),
        },
    )


@login_required
@require_GET
def download(request, pk):
    return _send_download(request, _owned_or_404(request, pk, "download"))


@login_required
@require_GET
def view_file(request, pk):
    """Vista en línea de imágenes y PDF (un HEIC se entrega como su JPEG de vista previa).
    Word y Excel nunca van en línea: responden como descarga."""
    doc = _owned_or_404(request, pk, "view")
    kind = serializers.preview_kind(doc)
    if kind is None:
        return _send_download(request, doc)
    if doc.file_type in ("image/heic", "image/heif"):
        fieldfile, content_type = doc.preview, "image/jpeg"
        filename = os.path.splitext(download_filename(doc))[0] + ".jpg"
    else:
        fieldfile, content_type, filename = doc.file, doc.file_type, download_filename(doc)
    response = _serve_private(
        fieldfile, content_type=content_type, filename=filename, as_attachment=False
    )
    # Solo aquí se permite incrustar la respuesta (el PDF en un <iframe> de la propia app)
    response["X-Frame-Options"] = "SAMEORIGIN"
    return response


# --- editar, reemplazar, favorito y eliminar ---------------------------------------------------


def _detail_url(pk):
    return reverse("documents:detail", kwargs={"pk": pk})


def _json_body(request):
    try:
        body = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return {}
    return body if isinstance(body, dict) else {}


@login_required
@require_http_methods(["PUT"])
@json_format_required
def update(request, pk):
    """Edita nombre, categoría, etiquetas, nota y vencimiento (el archivo se cambia con «replace»)."""
    doc = _owned_or_404(request, pk, "edit", with_tags=True)
    back = _detail_url(doc.pk)
    try:
        data = serializers.DocumentSchema().load(serializers.clean_json(_json_body(request)))
        data["tags"] = serializers.normalize_tag_names(data["tags"])
    except ValidationError as err:
        errors = flatten_errors(err, EDIT)
        return _reject(
            request, "edit", "invalid_form", _("Please fix the errors below."), errors,
            to=back, doc_id=doc.pk, campos=",".join(errors),
        )  # fmt: skip
    category = serializers.user_category(request.user, data["category"])
    if category is None:
        msg = _("Choose a valid category.")
        return _reject(
            request,
            "edit",
            "invalid_category",
            msg,
            {f"{EDIT}category": msg},
            to=back,
            doc_id=doc.pk,
        )

    changed = []
    name = data["name"].strip()
    before_tags = sorted(t.name for t in doc.tags.all())
    for field, value in (
        ("name", name),
        ("category", category),
        ("note", data["note"]),
        ("expiration_date", data["expiration_date"]),
    ):
        if getattr(doc, field) != value:
            setattr(doc, field, value)
            changed.append(field)
    if "expiration_date" in changed:
        doc.expiry_notified_at = None  # fecha nueva: vuelve a avisar cuando esté por vencer
        doc.expiry_email_stage = 0
    new_tags = services.get_or_create_tags(request.user, data["tags"])
    if sorted(t.name for t in new_tags) != before_tags:
        changed.append("tags")
    doc.save()
    doc.tags.set(new_tags)
    log_ok(
        "documents", "edit", request.user, "documento actualizado",
        doc_id=doc.pk, name=doc.name, changes=",".join(changed) or "ninguno",
    )  # fmt: skip
    if changed:
        activity.record(request, "document_edited", doc)
    share_flash(request, success=_("Changes saved."))
    return redirect(back)


@login_required
@require_http_methods(["POST"])
def replace(request, pk):
    """Cambia el archivo conservando nombre, categoría, etiquetas y nota. Lo anterior se borra al confirmar."""
    started = time.monotonic()
    doc = _owned_or_404(request, pk, "replace")
    back = _detail_url(doc.pk)
    uploaded = request.FILES.get("file")
    if uploaded is None:
        msg = _("Choose a file to upload.")
        return _reject(
            request, "replace", "no_file", msg, {f"{REPLACE}file": msg}, to=back, doc_id=doc.pk
        )
    try:
        validated = validate_upload(uploaded)
    except UploadError as exc:
        return _reject(
            request, "replace", exc.code, exc.message, {f"{REPLACE}file": exc.message},
            to=back, doc_id=doc.pk, archivo=uploaded.name, **exc.detail,
        )  # fmt: skip
    if validated.sha256 == doc.sha256:
        msg = _("This is the same file the document already has.")
        return _reject(
            request, "replace", "same_file", msg, {f"{REPLACE}file": msg},
            to=back, doc_id=doc.pk, archivo=uploaded.name,
        )  # fmt: skip

    before = (doc.file_type, doc.file_size)
    try:
        services.replace_file(request.user, doc, uploaded, validated)
    except Exception:
        # replace_file ya registró la traza con su causa
        share_flash(request, error=_("The file could not be replaced. Please try again."))
        return redirect(back)
    duplicate = (
        Document.objects.filter(owner=request.user, sha256=doc.sha256)
        .exclude(pk=doc.pk)
        .order_by("created_at")
        .first()
    )
    log_ok(
        "documents", "replace", request.user, "archivo reemplazado correctamente",
        doc_id=doc.pk, name=doc.name, old_type=before[0], new_type=doc.file_type,
        old_size=human_size(before[1]), new_size=human_size(doc.file_size),
        sha256=doc.sha256[:12], thumbnail=bool(doc.thumbnail),
        duplicate_of=duplicate.pk if duplicate else None,
        ms=round((time.monotonic() - started) * 1000),
    )  # fmt: skip
    activity.record(request, "document_replaced", doc)
    if duplicate:
        share_flash(
            request,
            success=_("File replaced. You already had this file as “%(name)s”.")
            % {"name": duplicate.name},
        )
    else:
        share_flash(request, success=_("File replaced."))
    return redirect(back)


@login_required
@require_http_methods(["POST"])
def favorite(request, pk):
    doc = _owned_or_404(request, pk, "favorite")
    doc.is_favorite = not doc.is_favorite
    doc.save(update_fields=["is_favorite", "updated_at"])
    log_ok(
        "documents", "favorite", request.user,
        "marcado como favorito" if doc.is_favorite else "quitado de favoritos",
        doc_id=doc.pk, name=doc.name,
    )  # fmt: skip
    return redirect(
        back_to(request, _detail_url(doc.pk))
    )  # vuelve a donde se pulsó (lista o detalle)


def remove(request, pk):
    """Lleva el documento a la papelera: se puede restaurar durante 30 días; después se borra con
    sus archivos (`core/trash.py`)."""
    doc = _owned_or_404(request, pk, "delete")
    move_to_trash(doc)
    log_ok(
        "documents", "delete", request.user, "documento movido a la papelera",
        doc_id=doc.pk, name=doc.name, type=doc.file_type, size=human_size(doc.file_size),
    )  # fmt: skip
    activity.record(request, "document_trashed", doc)
    share_flash(
        request,
        success=_("Document moved to the trash. You can restore it for 30 days."),
        undo=undo_payload("document", [doc]),
    )
    return redirect("documents:index")


@login_required
@require_POST
@json_format_required
def bulk_remove(request):
    """Lleva varios documentos a la papelera de una vez (selección múltiple). Solo los del usuario:
    un id ajeno o inexistente se ignora (no se avisa de que existe)."""
    ids = read_ids(read_json(request).get("ids"))
    if not ids:
        log_rejected("documents", "bulk-delete", request.user, "sin documentos que mover", causa="empty")  # fmt: skip
        share_flash(request, error=_("Select at least one document."))
        return redirect(back_to(request, reverse("documents:index")))
    docs = list(Document.objects.filter(owner=request.user, pk__in=ids))
    for doc in docs:
        move_to_trash(doc)
        activity.record(request, "document_trashed", doc)
    log_ok(
        "documents", "bulk-delete", request.user, "documentos movidos a la papelera",
        count=len(docs), asked=len(ids),
    )  # fmt: skip
    share_flash(
        request,
        success=ngettext(
            "%(count)s document moved to the trash. You can restore it for 30 days.",
            "%(count)s documents moved to the trash. You can restore them for 30 days.",
            len(docs),
        )
        % {"count": len(docs)},
        undo=undo_payload("document", docs),
    )
    return redirect(back_to(request, reverse("documents:index"), same_page=True))


@login_required
@require_POST
@json_format_required
def bulk_update(request):
    """Cambia la categoría y/o añade etiquetas a varios documentos a la vez (selección múltiple). Solo los del usuario:
    un id ajeno o inexistente se ignora."""
    body = read_json(request)
    ids = read_ids(body.get("ids"))
    back = back_to(request, reverse("documents:index"), same_page=True)
    category = None
    if body.get("category"):
        category = serializers.user_category(request.user, body["category"])
        if category is None:
            log_rejected("documents", "bulk-update", request.user, "categoría inválida", causa="invalid_category")  # fmt: skip
            share_flash(request, error=_("Choose a valid category."))
            return redirect(back)
    try:
        tag_names = serializers.normalize_tag_names(
            [t for t in body.get("add_tags", []) if isinstance(t, str)]
            if isinstance(body.get("add_tags", []), list)
            else []
        )
    except ValidationError:
        share_flash(request, error=_("A tag can have at most 50 characters."))
        return redirect(back)
    if not ids or (category is None and not tag_names):
        log_rejected("documents", "bulk-update", request.user, "nada que cambiar", causa="empty")  # fmt: skip
        share_flash(request, error=_("Choose what to change."))
        return redirect(back)
    docs = list(Document.objects.filter(owner=request.user, pk__in=ids))
    tags = services.get_or_create_tags(request.user, tag_names)
    for doc in docs:
        if category is not None and doc.category_id != category.pk:
            doc.category = category
            doc.save(update_fields=["category", "updated_at"])
        if tags:
            doc.tags.add(*tags)
        activity.record(request, "document_edited", doc)
    log_ok(
        "documents", "bulk-update", request.user, "documentos actualizados en lote",
        count=len(docs), asked=len(ids), category=bool(category), tags=len(tags),
    )  # fmt: skip
    share_flash(
        request,
        success=ngettext(
            "%(count)s document updated.",
            "%(count)s documents updated.",
            len(docs),
        )
        % {"count": len(docs)},
    )
    return redirect(back)


@login_required
@require_http_methods(["GET", "POST", "DELETE"])
def back_side(request, pk):
    """/documents/<id>/back : GET ver (o `?download=1`) · POST añadir o cambiar · DELETE quitar el reverso."""
    if request.method == "POST":
        return _set_back(request, pk)
    if request.method == "DELETE":
        return _remove_back(request, pk)
    doc = _owned_or_404(request, pk, "back")
    if not doc.back:
        raise Http404
    download = request.GET.get("download") in TRUE_VALUES
    if download:
        log_ok(
            "documents",
            "download",
            request.user,
            "reverso descargado",
            doc_id=doc.pk,
            name=doc.name,
        )
        activity.record(request, "document_downloaded", doc)
    filename = f"{os.path.splitext(download_filename(doc))[0]} ({_('back')}).jpg"
    response = _serve_private(
        doc.back, content_type="image/jpeg", filename=filename, as_attachment=download
    )
    response["X-Frame-Options"] = "SAMEORIGIN"
    return response


def _set_back(request, pk):
    started = time.monotonic()
    doc = _owned_or_404(request, pk, "back")
    back = _detail_url(doc.pk)
    uploaded = request.FILES.get("back")
    try:
        if uploaded is None:
            raise UploadError("no_file", _("Choose a file to upload."))
        if serializers.preview_kind(doc) != "image":
            raise UploadError("back_needs_photo", _("Only photos can have a back side."))
        validated = validate_back(uploaded)
    except UploadError as exc:
        return _reject(
            request, "back", exc.code, exc.message, {f"{BACK}back": exc.message},
            to=back, doc_id=doc.pk, **exc.detail,
        )  # fmt: skip
    had_back = bool(doc.back)
    try:
        services.set_back(request.user, doc, uploaded, validated)
    except Exception:
        share_flash(request, error=_("The back side could not be saved. Please try again."))
        return redirect(back)
    log_ok(
        "documents", "back", request.user, "reverso cambiado" if had_back else "reverso añadido",
        doc_id=doc.pk, name=doc.name, size=human_size(validated.size),
        ms=round((time.monotonic() - started) * 1000),
    )  # fmt: skip
    activity.record(request, "back_saved", doc)
    share_flash(request, success=_("Back side saved."))
    return redirect(back)


def _remove_back(request, pk):
    doc = _owned_or_404(request, pk, "back")
    if doc.back:
        services.remove_back(doc)
        log_ok("documents", "back", request.user, "reverso quitado", doc_id=doc.pk, name=doc.name)
        activity.record(request, "back_removed", doc)
    share_flash(request, success=_("Back side removed."))
    return redirect(_detail_url(doc.pk))
