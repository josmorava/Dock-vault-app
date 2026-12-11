"""Avisos de notas y documentos (spec 03 §11): qué está pendiente y qué se muestra en `/reminders/`.

Cuentan como pendientes: los recordatorios de notas que ya llegaron y no se marcaron «Entendido», y las
notas y documentos vencidos o por vencer (≤ 30 días). Un documento vencido sigue contando hasta que se
actualice su fecha: es justo lo que hay que resolver.
"""

from django.urls import reverse
from django.utils import timezone

from apps.documents.models import Document
from apps.notes.models import Note

from .dates import soon_limit, today

UPCOMING_LIMIT = 20
SECTIONS = ("reminders", "expired", "soon", "upcoming")


def _due_reminders(user, now):
    return Note.objects.filter(owner=user, remind_at__lte=now, reminder_seen_at__isnull=True)


def pending_count(user):
    now = timezone.now()
    limit = soon_limit()
    return (
        _due_reminders(user, now).count()
        + Note.objects.filter(owner=user, due_date__lte=limit).count()
        + Document.objects.filter(owner=user, expiration_date__lte=limit).count()
    )


def note_url(note):
    return f"{reverse('notes:index')}?open={note.pk}"


def document_url(doc):
    return reverse("documents:detail", kwargs={"pk": doc.pk})


def _note_item(note, **extra):
    return {"kind": "note", "id": str(note.pk), "title": note.title, "url": note_url(note), **extra}


def _doc_item(doc, **extra):
    return {
        "kind": "document",
        "id": str(doc.pk),
        "title": doc.name,
        "url": document_url(doc),
        **extra,
    }


def _local_minutes(moment):
    return timezone.localtime(moment).strftime("%Y-%m-%dT%H:%M")


def collect(user):
    """Las cuatro secciones de la página de avisos."""
    now, day, limit = timezone.now(), today(), soon_limit()
    notes = Note.objects.filter(owner=user)
    docs = Document.objects.filter(owner=user)

    def dated(note_qs, doc_qs):
        items = [_note_item(n, date=n.due_date.isoformat()) for n in note_qs] + [
            _doc_item(d, date=d.expiration_date.isoformat()) for d in doc_qs
        ]
        return sorted(items, key=lambda item: (item["date"], item["title"].lower()))

    return {
        "reminders": [
            _note_item(n, remind_at=_local_minutes(n.remind_at))
            for n in _due_reminders(user, now).order_by("-remind_at")
        ],
        "expired": dated(notes.filter(due_date__lt=day), docs.filter(expiration_date__lt=day)),
        "soon": dated(
            notes.filter(due_date__gte=day, due_date__lte=limit),
            docs.filter(expiration_date__gte=day, expiration_date__lte=limit),
        ),
        "upcoming": [
            _note_item(n, remind_at=_local_minutes(n.remind_at))
            for n in notes.filter(remind_at__gt=now).order_by("remind_at")[:UPCOMING_LIMIT]
        ],
    }
