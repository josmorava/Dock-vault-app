"""Ajustes → Organización: las categorías de cada persona y sus etiquetas.

Cada usuario tiene SUS categorías: las 8 base se le copian al crear la cuenta (bloqueadas) y puede renombrarlas,
cambiarles el color, bloquearlas o desbloquearlas y eliminarlas. Una categoría bloqueada no se elimina; una con
documentos, solo si se indica a qué otra categoría pasan (`move_to`). Las etiquetas se renombran y se borran (se quitan de los documentos, que no se borran). Todo se filtra por
`owner=request.user`; lo ajeno responde 404 y queda en el log.
"""

import json

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils.translation import ngettext
from django.views.decorators.http import require_http_methods
from marshmallow import ValidationError

from apps.core.collation import spanish_order
from apps.core.decorators import json_format_required
from apps.core.logs import log_ok, log_rejected
from apps.core.navigation import back_to
from apps.core.schemas import flatten_errors
from utils.inertia_compat import share_flash

from . import serializers
from .categories import BASE_NAMES, DEFAULT_CATEGORIES, STICKER_COLORS, ensure_user_categories
from .models import Category, Document, Tag
from .views import _json_body, _reject

MAX_PINNED = 6  # atajos en el menú lateral (categorías y etiquetas juntas)
CATEGORY = "org_category."  # prefijo de los errores del formulario de categorías
TAG = "org_tag."  # …y del de etiquetas


def organization_props(user):
    """Lo que necesita la pestaña «Organización» de Ajustes (con el número de documentos de cada cosa)."""
    categories = serializers.ordered_categories(
        Category.objects.filter(owner=user).annotate(
            count=Count("documents", filter=Q(documents__deleted_at__isnull=True))
        )
    )
    have = {c.code for c in categories if c.code}
    return {
        "org_categories": [
            {
                "id": str(c.id),
                "name": c.display_name,
                "color": c.color,
                "locked": c.is_locked,
                "is_base": bool(c.code),
                "pinned": c.is_pinned,
                "count": c.count,
            }
            for c in categories
        ],
        # categorías base que la persona eliminó y puede volver a añadir
        "org_missing_categories": [
            {"code": code, "name": _(msgid), "color": color}
            for code, msgid, color in DEFAULT_CATEGORIES
            if code not in have
        ],
        "org_tags": [
            {"id": str(t.id), "name": t.name, "pinned": t.is_pinned, "count": t.count}
            for t in Tag.objects.filter(owner=user)
            .annotate(count=Count("documents", filter=Q(documents__deleted_at__isnull=True)))
            .order_by(spanish_order("name"))
        ],
        "sticker_colors": STICKER_COLORS,
        "pin_limit": MAX_PINNED,
    }


def _back(request):
    """A Ajustes, en la pestaña en la que estaba (`?tab=`)."""
    return back_to(request, reverse("settings"), same_page=True)


def _own(model, request, pk, action):
    """El objeto del usuario o 404 (uno ajeno responde igual que uno inexistente)."""
    obj = model.objects.filter(pk=pk, owner=request.user).first()
    if obj is None:
        log_rejected(
            "documents",
            action,
            request.user,
            "no encontrado o de otro usuario",
            causa="not_found",
            id=pk,
        )
        raise Http404
    return obj


def _name_problem(user, name, exclude=None):
    """(causa, mensaje) si ya hay otra categoría con ese nombre. Se compara también con el nombre traducido de las
    base («Salud» y «Health» son la misma)."""
    key = name.casefold()
    for category in Category.objects.filter(owner=user):
        if category.pk != exclude and key in {
            category.name.casefold(),
            category.display_name.casefold(),
        }:
            return "duplicate_name", _("You already have a category with that name.")
    return None


# --- categorías --------------------------------------------------------------------------------


@login_required
@require_http_methods(["POST"])
@json_format_required
def create_category(request):
    try:
        data = serializers.CategorySchema().load(_json_body(request))
    except ValidationError as err:
        errors = flatten_errors(err, CATEGORY)
        return _reject(
            request, "category-create", "invalid_form", _("Please fix the errors below."),
            errors, to=_back(request), campos=",".join(errors),
        )  # fmt: skip
    if problem := _name_problem(request.user, data["name"]):
        causa, msg = problem
        return _reject(
            request, "category-create", causa, msg, {f"{CATEGORY}name": msg}, to=_back(request),
            name=data["name"],
        )  # fmt: skip
    category = Category.objects.create(owner=request.user, name=data["name"], color=data["color"])
    log_ok(
        "documents", "category-create", request.user, "categoría creada",
        id=category.pk, name=category.name, color=category.color,
    )  # fmt: skip
    share_flash(request, success=_("Category created."))
    return redirect(_back(request))


@login_required
@require_http_methods(["PUT", "DELETE"])
def category_detail(request, pk):
    """/settings/categories/<id> : PUT renombrar o cambiar de color · DELETE eliminar (si no está bloqueada; con documentos, `move_to`)."""
    if request.method == "DELETE":
        return delete_category(request, pk)
    return update_category(request, pk)


@json_format_required
def update_category(request, pk):
    category = _own(Category, request, pk, "category-update")
    try:
        data = serializers.CategorySchema().load(_json_body(request))
    except ValidationError as err:
        errors = flatten_errors(err, CATEGORY)
        return _reject(
            request, "category-update", "invalid_form", _("Please fix the errors below."),
            errors, to=_back(request), id=category.pk, campos=",".join(errors),
        )  # fmt: skip
    if problem := _name_problem(request.user, data["name"], exclude=category.pk):
        causa, msg = problem
        return _reject(
            request, "category-update", causa, msg, {f"{CATEGORY}name": msg}, to=_back(request),
            id=category.pk, name=data["name"],
        )  # fmt: skip
    changes = [f for f in ("name", "color") if getattr(category, f) != data[f]]
    category.name, category.color = data["name"], data["color"]
    category.save()
    log_ok(
        "documents", "category-update", request.user, "categoría actualizada",
        id=category.pk, name=category.name, changes=",".join(changes) or "ninguno",
    )  # fmt: skip
    share_flash(request, success=_("Category saved."))
    return redirect(_back(request))


@login_required
@require_http_methods(["PUT"])
@json_format_required
def lock_category(request, pk):
    """Cierra o abre el candado de una categoría (bloqueada = no se puede eliminar). No muestra aviso: el candado
    ya cambia en pantalla."""
    category = _own(Category, request, pk, "category-lock")
    locked = _json_body(request).get("locked")
    if not isinstance(locked, bool):
        return _reject(
            request, "category-lock", "invalid_form", _("Please fix the errors below."),
            to=_back(request), id=category.pk,
        )  # fmt: skip
    if category.is_locked != locked:
        category.is_locked = locked
        category.save(update_fields=["is_locked"])
    log_ok(
        "documents", "category-lock", request.user,
        "categoría bloqueada" if locked else "categoría desbloqueada",
        id=category.pk, name=category.name,
    )  # fmt: skip
    return redirect(_back(request))


def _set_pinned(request, model, pk, action):
    """Fija o suelta un atajo del menú lateral. No muestra aviso de éxito: el cambio se ve al instante en pantalla."""
    obj = _own(model, request, pk, action)
    pinned = _json_body(request).get("pinned")
    if not isinstance(pinned, bool):
        return _reject(
            request, action, "invalid_form", _("Please fix the errors below."),
            to=_back(request), id=obj.pk,
        )  # fmt: skip
    if pinned and not obj.is_pinned:
        total = sum(
            m.objects.filter(owner=request.user, is_pinned=True).count() for m in (Category, Tag)
        )
        if total >= MAX_PINNED:
            return _reject(
                request, action, "pin_limit",
                _("You can pin up to %(max)s shortcuts. Unpin one first.") % {"max": MAX_PINNED},
                to=_back(request), id=obj.pk,
            )  # fmt: skip
    if obj.is_pinned != pinned:
        obj.is_pinned = pinned
        obj.save(update_fields=["is_pinned"])
    log_ok(
        "documents", action, request.user,
        "atajo fijado" if pinned else "atajo quitado", id=obj.pk, name=obj.name,
    )  # fmt: skip
    return redirect(_back(request))


@login_required
@require_http_methods(["PUT"])
@json_format_required
def pin_category(request, pk):
    return _set_pinned(request, Category, pk, "category-pin")


@login_required
@require_http_methods(["PUT"])
@json_format_required
def pin_tag(request, pk):
    return _set_pinned(request, Tag, pk, "tag-pin")


def _move_target(request, category):
    """La categoría a la que mover los documentos antes de borrar (`{"move_to": id}`), si es del usuario."""
    try:
        move_to = json.loads(request.body or b"{}").get("move_to")
    except (json.JSONDecodeError, AttributeError):
        return None
    if not move_to:
        return None
    try:
        return (
            Category.objects.exclude(pk=category.pk).filter(owner=request.user, pk=move_to).first()
        )
    except (ValueError, DjangoValidationError):
        return None


def _trash_fallback(user, category):
    """Categoría para los documentos en la papelera de una categoría que se borra: «Otros» o la primera."""
    others = Category.objects.filter(owner=user).exclude(pk=category.pk)
    return others.filter(code="other").first() or others.order_by("name").first()


def delete_category(request, pk):
    category = _own(Category, request, pk, "category-delete")
    if category.is_locked:
        msg = _("This category is locked. Unlock it to delete it.")
        return _reject(
            request, "category-delete", "locked", msg, to=_back(request), id=category.pk,
        )  # fmt: skip
    count = category.documents.count()  # solo los que no están en la papelera
    in_trash = Document.all_objects.trashed().filter(category=category)
    target = _move_target(request, category) if count else None
    if not count and in_trash.exists():
        # Solo tiene documentos en la papelera: pasan a otra categoría para poder restaurarlos después
        target = _trash_fallback(request.user, category)
        if target is None:
            msg = _("Its documents in the trash need another category. Create one first.")
            return _reject(request, "category-delete", "trash_needs_category", msg, to=_back(request), id=category.pk)  # fmt: skip
        in_trash.update(category=target)
    if count and target is not None:
        # «Mover sus documentos a…» y borrar en un paso
        with transaction.atomic():
            moved = category.documents.update(category=target)
            in_trash.update(category=target)  # y los de la papelera, para poder restaurarlos
            name = category.name
            category.delete()
        log_ok(
            "documents", "category-delete", request.user, "categoría eliminada tras mover sus documentos",
            id=pk, name=name, moved=moved, to=target.pk,
        )  # fmt: skip
        share_flash(
            request,
            success=ngettext(
                "Category deleted; its document is now in “%(target)s”.",
                "Category deleted; its %(count)s documents are now in “%(target)s”.",
                moved,
            )
            % {"count": moved, "target": target.display_name},
        )
        return redirect(_back(request))
    if count:
        msg = ngettext(
            "It has %(count)s document; move it to another category first.",
            "It has %(count)s documents; move them to another category first.",
            count,
        ) % {"count": count}
        return _reject(
            request, "category-delete", "has_documents", msg, to=_back(request), id=category.pk,
            documents=count,
        )  # fmt: skip
    name = category.name
    category.delete()
    log_ok("documents", "category-delete", request.user, "categoría eliminada", id=pk, name=name)
    share_flash(request, success=_("Category deleted."))
    return redirect(_back(request))


@login_required
@require_http_methods(["POST"])
@json_format_required
def restore_categories(request):
    """Vuelve a añadir categorías base que la persona había eliminado: una (`{"code": "vehicles"}`) o todas."""
    code = _json_body(request).get("code")
    if code is not None and not (isinstance(code, str) and code in BASE_NAMES):
        return _reject(
            request,
            "category-restore",
            "invalid_form",
            _("Please fix the errors below."),
            to=_back(request),
        )
    if code is not None and not Category.objects.filter(owner=request.user, code=code).exists():
        msgid = BASE_NAMES[code]
        problem = _name_problem(request.user, msgid) or _name_problem(request.user, _(msgid))
        if problem:  # otra categoría ya usa ese nombre: hay que renombrarla antes
            causa, msg = problem
            return _reject(request, "category-restore", causa, msg, to=_back(request), code=code)
    created = ensure_user_categories(request.user, Category, None if code is None else [code])
    if not created:
        msg = _("There is nothing to restore.")
        return _reject(
            request, "category-restore", "nothing_to_restore", msg, to=_back(request), code=code
        )
    log_ok(
        "documents", "category-restore", request.user, "categorías base restauradas",
        created=created, code=code,
    )  # fmt: skip
    share_flash(
        request,
        success=ngettext("Category restored.", "%(count)s categories restored.", created)
        % {"count": created},
    )
    return redirect(_back(request))


# --- etiquetas ---------------------------------------------------------------------------------


@login_required
@require_http_methods(["PUT", "DELETE"])
def tag_detail(request, pk):
    """/settings/tags/<id> : PUT renombrar · DELETE borrar (se quita de los documentos, que no se borran)."""
    if request.method == "DELETE":
        return delete_tag(request, pk)
    return update_tag(request, pk)


@json_format_required
def update_tag(request, pk):
    tag = _own(Tag, request, pk, "tag-update")
    try:
        data = serializers.TagSchema().load(_json_body(request))
    except ValidationError as err:
        errors = flatten_errors(err, TAG)
        return _reject(
            request, "tag-update", "invalid_form", _("Please fix the errors below."),
            errors, to=_back(request), id=tag.pk, campos=",".join(errors),
        )  # fmt: skip
    if (
        Tag.objects.filter(owner=request.user, name__iexact=data["name"])
        .exclude(pk=tag.pk)
        .exists()
    ):
        msg = _("You already have a tag with that name.")
        return _reject(
            request, "tag-update", "duplicate_name", msg, {f"{TAG}name": msg}, to=_back(request),
            id=tag.pk, name=data["name"],
        )  # fmt: skip
    old = tag.name
    tag.name = data["name"]
    tag.save()
    log_ok(
        "documents", "tag-update", request.user, "etiqueta renombrada",
        id=tag.pk, old=old, name=tag.name, documents=tag.documents.count(),
    )  # fmt: skip
    share_flash(request, success=_("Tag saved."))
    return redirect(_back(request))


def delete_tag(request, pk):
    tag = _own(Tag, request, pk, "tag-delete")
    documents = tag.documents.count()
    name = tag.name
    tag.delete()  # solo quita la etiqueta de los documentos; ellos se quedan
    log_ok(
        "documents", "tag-delete", request.user, "etiqueta eliminada",
        id=pk, name=name, documents=documents,
    )  # fmt: skip
    share_flash(request, success=_("Tag deleted."))
    return redirect(_back(request))


@login_required
@require_http_methods(["DELETE"])
def delete_unused_tags(request):
    """«Borrar las que no se usan»: las etiquetas del usuario sin ningún documento."""
    unused = (
        Tag.objects.filter(owner=request.user)
        .annotate(n=Count("documents", filter=Q(documents__deleted_at__isnull=True)))
        .filter(n=0)
    )
    count, _rows = Tag.objects.filter(pk__in=list(unused.values_list("pk", flat=True))).delete()
    log_ok(
        "documents", "tags-delete-unused", request.user, "etiquetas sin uso eliminadas", count=count
    )
    share_flash(
        request,
        success=ngettext("%(count)s unused tag deleted.", "%(count)s unused tags deleted.", count)
        % {"count": count},
    )
    return redirect(_back(request))
