"""Pantalla de Inicio (solo administradores): un resumen de la cuenta con lo que conviene mirar primero (lo que está
por vencer, lo último que se guardó y lo último que se hizo). Las demás cuentas entran directo a sus documentos."""

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.db.models.functions import Coalesce
from django.shortcuts import redirect
from django.views.decorators.http import require_GET

from apps.core.dates import expiry_status, soon_limit, today
from apps.documents import serializers
from apps.documents.models import Document
from apps.notes.models import Note
from apps.users import activity
from utils.inertia_compat import render_inertia

EXPIRING_SHOWN = 6
LATEST_DOCUMENTS = 6
LATEST_ACTIVITY = 5


def _days_left(expiration_date):
    return (expiration_date - today()).days


def _expiring_notes(user):
    """Notas vencidas o que vencen en 30 días o menos."""
    notes = Note.objects.filter(owner=user, due_date__lte=soon_limit()).order_by("due_date", "id")
    return [
        {
            "id": str(note.id),
            "title": note.title,
            "due_date": note.due_date.isoformat(),
            "days_left": _days_left(note.due_date),
            "expiry_status": expiry_status(note.due_date),
        }
        for note in notes[:EXPIRING_SHOWN]
    ], notes.count()


def _expiring(user):
    """Documentos vencidos o que vencen en 30 días o menos, los más urgentes primero."""
    qs = (
        Document.objects.filter(owner=user, expiration_date__lte=soon_limit())
        .select_related("category")
        .prefetch_related("tags")
        .order_by("expiration_date", "id")
    )
    total = qs.count()
    items = []
    for doc in qs[:EXPIRING_SHOWN]:
        item = serializers.serialize_document(doc)
        item["days_left"] = _days_left(doc.expiration_date)
        item["expiry_status"] = expiry_status(doc.expiration_date)
        items.append(item)
    return items, total


@login_required
@require_GET
def dashboard(request):
    user = request.user
    if not user.is_admin:
        return redirect("documents:index")
    documents = Document.objects.filter(owner=user)
    notes = Note.objects.filter(owner=user)
    expiring, expiring_total = _expiring(user)
    expiring_notes, expiring_notes_total = _expiring_notes(user)
    latest = (
        documents.select_related("category").prefetch_related("tags").order_by("-created_at", "-id")
    )
    used = documents.aggregate(total=Coalesce(Sum("file_size"), 0))["total"]
    doc_count, note_count = documents.count(), notes.count()
    return render_inertia(
        request,
        "Home/Index",
        {
            "counts": {"documents": doc_count, "notes": note_count},
            "storage": {"bytes": used, "plan_bytes": settings.STORAGE_PLAN_GB * 1024**3},
            "expiring": expiring,
            "expiring_total": expiring_total,
            "expiring_notes": expiring_notes,
            "expiring_notes_total": expiring_notes_total,
            "latest_documents": [
                serializers.serialize_document(doc) for doc in latest[:LATEST_DOCUMENTS]
            ],
            "activity": activity.recent(user, LATEST_ACTIVITY),
        },
    )
