import json

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import F, Q
from django.http import Http404
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import ngettext
from django.views.decorators.http import require_http_methods, require_POST
from inertia import merge
from marshmallow import ValidationError

from apps.core.bulk import read_ids, read_json
from apps.core.collation import spanish_order
from apps.core.dates import expiry_status
from apps.core.decorators import json_format_required
from apps.core.logs import log_ok, log_rejected
from apps.core.navigation import back_to
from apps.core.pagination import page_window
from apps.core.schemas import flatten_errors
from apps.core.trash import move_to_trash, undo_payload
from apps.users import activity
from utils.inertia_compat import render_inertia, share_flash

from .models import Note
from .schemas import MAX_CONTENT, MAX_TITLE, NoteSchema

PAGE_SIZE = 15
FORM = "note."  # prefijo de los errores del formulario de notas

SORTS = {
    "recent": ("-updated_at", "-id"),
    # por título sin acentos ni mayúsculas, como en Documentos («Álvaro» no va detrás de «Zeta»)
    "title": (spanish_order("title"), "id"),
    # las que vencen antes, primero; las que no tienen fecha, al final
    "due": (F("due_date").asc(nulls_last=True), spanish_order("title"), "id"),
}


def parse_filters(params):
    """Parámetros de la URL → filtros normalizados. Lo que no se entiende se ignora (nunca da error)."""
    sort = params.get("sort", "")
    return {"q": params.get("q", "").strip()[:100], "sort": sort if sort in SORTS else "recent"}


def filter_notes(qs, filters):
    if filters["q"]:
        query = filters["q"]
        qs = qs.filter(Q(title__unaccent__icontains=query) | Q(content__unaccent__icontains=query))
    return qs.order_by(*SORTS[filters["sort"]])


def local_minutes(moment):
    """Momento con zona → «AAAA-MM-DDTHH:MM» en la hora de la app (lo que muestra y edita el navegador)."""
    return timezone.localtime(moment).strftime("%Y-%m-%dT%H:%M") if moment else None


def reminder_status(note, now=None):
    """'due' si el recordatorio ya llegó y no se marcó «Entendido»; 'scheduled' si está por llegar."""
    if not note.remind_at:
        return None
    if note.remind_at <= (now or timezone.now()):
        return None if note.reminder_seen_at else "due"
    return "scheduled"


def serialize_note(note):
    return {
        "id": str(note.id),
        "title": note.title,
        "content": note.content,
        "due_date": note.due_date.isoformat() if note.due_date else None,
        "expiry_status": expiry_status(note.due_date),
        "remind_at": local_minutes(note.remind_at),
        "reminder_status": reminder_status(note),
        "created_at": note.created_at.isoformat(),
        "updated_at": note.updated_at.isoformat(),
    }


def _back(request):
    """Vuelve a la lista tal como estaba (con su búsqueda y orden) si el navegador la indica; si no, a la lista."""
    return redirect(back_to(request, reverse("notes:index")))


def _json_body(request):
    try:
        body = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return {}
    return body if isinstance(body, dict) else {}


FIELDS = ("title", "content", "due_date", "remind_at")


def _minute(moment):
    """El formulario trabaja al minuto: así se compara un recordatorio guardado con el que llega."""
    return moment.replace(second=0, microsecond=0) if moment else None


def _changed(note, data):
    return [
        f
        for f in FIELDS
        if (
            _minute(getattr(note, f)) != _minute(data[f])
            if f == "remind_at"
            else getattr(note, f) != data[f]
        )
    ]


def _reject_form(request, action, causa, errors, **context):
    log_rejected(
        "notes", action, request.user, "cambios rechazados",
        causa=causa, campos=",".join(errors), **context,
    )  # fmt: skip
    share_flash(request, error=_("Please fix the errors below."), errors=errors)
    return None, _back(request)


def _load_form(request, action, current=None, **context):
    """Valida el cuerpo; devuelve (datos, None) o (None, respuesta de rechazo). Nunca registra el texto.

    El recordatorio llega en la hora de la app (sin zona) y se localiza aquí. No se admite uno en el pasado,
    salvo que sea el mismo que ya tenía la nota (editar el título de una nota avisada no debe fallar)."""
    body = _json_body(request)
    try:
        data = NoteSchema().load({k: body[k] for k in FIELDS if k in body})
    except ValidationError as err:
        return _reject_form(request, action, "invalid_form", flatten_errors(err, FORM), **context)
    if data["remind_at"] is not None:
        data["remind_at"] = timezone.make_aware(data["remind_at"])
        unchanged = current is not None and _minute(current.remind_at) == data["remind_at"]
        if not unchanged and data["remind_at"] <= timezone.now():
            msg = _("Choose a moment in the future.")
            return _reject_form(
                request, action, "reminder_in_past", {f"{FORM}remind_at": msg}, **context
            )
    return data, None


def _owned_or_404(request, pk, action):
    """La nota del usuario o 404: una ajena responde igual que una inexistente, pero queda en el log."""
    note = Note.objects.filter(pk=pk, owner=request.user).first()
    if note is None:
        log_rejected(
            "notes", action, request.user, "nota no encontrada o de otro usuario",
            causa="not_found", note_id=pk,
        )  # fmt: skip
        raise Http404
    return note


def _opened(request):
    try:
        note = Note.objects.filter(owner=request.user, pk=request.GET.get("open")).first()
    except (ValueError, ValidationError, DjangoValidationError):
        return None
    return serialize_note(note) if note else None


@login_required
@require_http_methods(["GET", "POST"])
def notes(request):
    if request.method == "POST":
        return create(request)
    return index(request)


def index(request):
    page, start, stop = page_window(request, PAGE_SIZE)
    filters = parse_filters(request.GET)
    qs = filter_notes(Note.objects.filter(owner=request.user), filters)
    total = qs.count()
    items = list(qs[start:stop])
    return render_inertia(
        request,
        "Notes/Index",
        {
            # merge: «Cargar más» añade estas notas a las que ya se ven (mismo patrón que Documentos)
            "notes": merge([serialize_note(n) for n in items], match_on="id"),
            "pagination": {
                "page": page,
                "page_size": PAGE_SIZE,
                "total": total,
                "has_next": page * PAGE_SIZE < total,
            },
            "filters": filters,
            "limits": {"title": MAX_TITLE, "content": MAX_CONTENT},
            # ?open=<id>: la página de avisos abre esa nota directamente (aunque no esté entre las 15 primeras)
            "opened": _opened(request),
        },
    )


@json_format_required
def create(request):
    data, rejection = _load_form(request, "create")
    if rejection:
        return rejection
    note = Note.objects.create(owner=request.user, **data)
    log_ok(
        "notes", "create", request.user, "nota creada",
        note_id=note.pk, chars=len(note.content),
        due=bool(note.due_date), reminder=bool(note.remind_at),
    )  # fmt: skip
    activity.record(request, "note_created", note)
    share_flash(request, success=_("Note created."))
    return _back(request)


@login_required
@require_http_methods(["PUT", "DELETE"])
@json_format_required
def note(request, pk):
    """/notes/<id>/ : PUT editar · DELETE eliminar."""
    if request.method == "DELETE":
        return remove(request, pk)
    return update(request, pk)


def update(request, pk):
    obj = _owned_or_404(request, pk, "edit")
    data, rejection = _load_form(request, "edit", current=obj, note_id=obj.pk)
    if rejection:
        return rejection
    changed = _changed(obj, data)
    # una fecha nueva vuelve a armar sus avisos (push y «Entendido»)
    if "remind_at" in changed:
        obj.reminder_sent_at = obj.reminder_seen_at = None
    if "due_date" in changed:
        obj.due_notified_at = None
        obj.due_email_stage = 0
    for field in FIELDS:
        if (
            field != "remind_at" or field in changed
        ):  # sin cambios, se conserva el valor exacto guardado
            setattr(obj, field, data[field])
    obj.save()
    log_ok(
        "notes", "edit", request.user, "nota actualizada",
        note_id=obj.pk, chars=len(obj.content), changes=",".join(changed) or "ninguno",
    )  # fmt: skip
    if changed:
        activity.record(request, "note_edited", obj)
    share_flash(request, success=_("Changes saved."))
    return _back(request)


def remove(request, pk):
    obj = _owned_or_404(request, pk, "delete")
    move_to_trash(obj)  # 30 días en la papelera antes de borrarse para siempre
    log_ok(
        "notes",
        "delete",
        request.user,
        "nota movida a la papelera",
        note_id=obj.pk,
        chars=len(obj.content),
    )
    activity.record(request, "note_trashed", obj)
    share_flash(
        request,
        success=_("Note moved to the trash. You can restore it for 30 days."),
        undo=undo_payload("note", [obj]),
    )
    return _back(request)


@login_required
@require_POST
@json_format_required
def bulk_remove(request):
    """Lleva varias notas a la papelera de una vez (selección múltiple); solo las del usuario."""
    ids = read_ids(read_json(request).get("ids"))
    if not ids:
        log_rejected("notes", "bulk-delete", request.user, "sin notas que mover", causa="empty")
        share_flash(request, error=_("Select at least one note."))
        return _back(request)
    notes = list(Note.objects.filter(owner=request.user, pk__in=ids))
    for note in notes:
        move_to_trash(note)
        activity.record(request, "note_trashed", note)
    log_ok(
        "notes",
        "bulk-delete",
        request.user,
        "notas movidas a la papelera",
        count=len(notes),
        asked=len(ids),
    )
    share_flash(
        request,
        success=ngettext(
            "%(count)s note moved to the trash. You can restore it for 30 days.",
            "%(count)s notes moved to the trash. You can restore them for 30 days.",
            len(notes),
        )
        % {"count": len(notes)},
        undo=undo_payload("note", notes),
    )
    return _back(request)
