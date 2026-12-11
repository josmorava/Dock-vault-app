"""Papelera (spec 04): lo borrado se guarda 30 días, se puede restaurar o eliminar para siempre, y caduca sola."""

from datetime import timedelta

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.core import reminders, trash
from apps.core.storage import validate_upload
from apps.core.tests import files as f
from apps.documents import services
from apps.documents.models import Category, Document, Tag
from apps.notes.models import Note

pytestmark = pytest.mark.django_db


def add_doc(owner, name="Pasaporte", **extra):
    uploaded = f.upload("p.png", f.png_bytes())
    category = extra.pop("category", None) or Category.objects.get(owner=owner, code="identity")
    return services.build_document(
        owner,
        uploaded,
        validate_upload(uploaded),
        name=name,
        category=category,
        tags=extra.pop("tags", []),
        **extra,
    )


def trashed(obj, days_ago=0):
    obj.deleted_at = timezone.now() - timedelta(days=days_ago)
    obj.save(update_fields=["deleted_at"])
    return obj


def page(client, headers):
    return client.get("/trash/", **headers).json()["props"]


def test_trash_lists_deleted_documents_and_notes_newest_first(
    auto_login_user, user, inertia_headers
):
    doc = trashed(add_doc(user), days_ago=3)
    note = trashed(Note.objects.create(owner=user, title="Lista", content="Primera línea\nsegunda"))
    add_doc(user, name="Sigue")  # no está en la papelera
    props = page(auto_login_user, inertia_headers)
    assert [(i["kind"], i["title"]) for i in props["items"]] == [
        ("note", "Lista"),
        ("document", "Pasaporte"),
    ]
    assert props["items"][0]["detail"] == "Primera línea"
    assert (
        props["items"][1]["days_left"] in (26, 27)
        and props["items"][1]["detail"] == "PNG · Identidad"
    )
    assert props["retention_days"] == 30
    assert str(doc.pk) == props["items"][1]["id"] and str(note.pk) == props["items"][0]["id"]


def test_someone_elses_trash_is_invisible_and_untouchable(
    auto_login_user, create_user, inertia_headers
):
    other = create_user("otra@example.com")
    doc = trashed(add_doc(other))
    assert page(auto_login_user, inertia_headers)["items"] == []
    assert auto_login_user.post(f"/trash/document/{doc.pk}/restore").status_code == 404
    assert auto_login_user.delete(f"/trash/document/{doc.pk}").status_code == 404
    assert Document.all_objects.filter(pk=doc.pk).exists()


def test_restore_brings_it_back_with_its_tags(auto_login_user, user, inertia_headers):
    doc = trashed(add_doc(user, tags=["viaje"]))
    note = trashed(Note.objects.create(owner=user, title="Nota"))
    assert auto_login_user.post(f"/trash/document/{doc.pk}/restore").status_code == 302
    assert auto_login_user.post(f"/trash/note/{note.pk}/restore").status_code == 302
    assert Document.objects.get(pk=doc.pk).tags.get().name == "viaje"
    assert Note.objects.filter(pk=note.pk).exists()
    assert page(auto_login_user, inertia_headers)["flash"]["success"] == "Nota restaurada."


def test_an_active_item_is_not_in_the_trash(auto_login_user, user):
    doc = add_doc(user)
    assert auto_login_user.post(f"/trash/document/{doc.pk}/restore").status_code == 404
    assert (
        auto_login_user.post(f"/trash/folder/{doc.pk}/restore").status_code == 404
    )  # tipo desconocido


def test_delete_forever_removes_the_files_only_after_commit(
    auto_login_user, user, django_capture_on_commit_callbacks
):
    doc = trashed(add_doc(user))
    names = [doc.file.name, doc.thumbnail.name]
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        auto_login_user.delete(f"/trash/document/{doc.pk}")
    assert all(
        doc.file.storage.exists(n) for n in names
    )  # si la transacción se revierte, no se pierde nada
    for callback in callbacks:
        callback()
    assert not Document.all_objects.filter(pk=doc.pk).exists()
    assert not any(doc.file.storage.exists(n) for n in names)


def test_empty_trash_deletes_only_what_is_in_the_trash(auto_login_user, user, inertia_headers):
    keep = add_doc(user, name="Sigue")
    trashed(add_doc(user))
    trashed(Note.objects.create(owner=user, title="Nota"))
    auto_login_user.delete("/trash/")
    assert list(Document.all_objects.filter(owner=user)) == [keep]
    assert not Note.all_objects.filter(owner=user).exists()
    assert (
        page(auto_login_user, inertia_headers)["flash"]["success"]
        == "2 elementos eliminados para siempre."
    )


def test_after_30_days_everything_is_purged(user, create_user):
    old = trashed(add_doc(user), days_ago=31)
    recent = trashed(add_doc(user, name="Reciente"), days_ago=29)
    other = trashed(
        Note.objects.create(owner=create_user("b@example.com"), title="Vieja"), days_ago=40
    )
    call_command("purge_trash")
    assert not Document.all_objects.filter(pk=old.pk).exists()
    assert Document.all_objects.filter(pk=recent.pk).exists()
    assert not Note.all_objects.filter(pk=other.pk).exists()


def test_opening_the_trash_purges_what_expired(auto_login_user, user, inertia_headers):
    trashed(add_doc(user), days_ago=45)
    assert page(auto_login_user, inertia_headers)["items"] == []
    assert not Document.all_objects.filter(owner=user).exists()


def test_trashed_items_do_not_count_anywhere(auto_login_user, user, inertia_headers):
    soon = timezone.localdate() + timedelta(days=3)
    trashed(add_doc(user, tags=["viaje"], expiration_date=soon))
    trashed(Note.objects.create(owner=user, title="Pagar", due_date=soon))
    assert reminders.pending_count(user) == 0
    props = auto_login_user.get("/documents/?q=pasaporte", **inertia_headers).json()["props"]
    assert props["documents"] == [] and props["tags"][0]["count"] == 0


def test_deleting_a_category_moves_its_trashed_documents(auto_login_user, user):
    mine = Category.objects.create(owner=user, name="Mía")
    doc = trashed(add_doc(user, category=mine))
    response = auto_login_user.delete(f"/settings/categories/{mine.pk}")
    assert response.status_code in (302, 303)
    assert not Category.objects.filter(pk=mine.pk).exists()
    assert Document.all_objects.get(pk=doc.pk).category.code == "other"  # se podrá restaurar


def test_unused_tags_are_those_without_active_documents(auto_login_user, user):
    trashed(add_doc(user, tags=["vieja"]))
    add_doc(user, name="Otro", tags=["viva"])
    auto_login_user.delete("/settings/tags/unused")
    assert list(Tag.objects.filter(owner=user).values_list("name", flat=True)) == ["viva"]


def test_purge_counts_what_it_removes(user):
    trashed(add_doc(user), days_ago=31)
    assert trash.purge_expired() == 1


def test_just_deleted_shows_the_full_30_days(user):
    note = trashed(Note.objects.create(owner=user, title="Nota"))
    assert trash.serialize(note, timezone.now())["days_left"] == 30


# --- selección múltiple -------------------------------------------------------------------------


def bulk(client, action, items):
    from conftest import post_json

    return post_json(client, "/trash/bulk", {"action": action, "items": items})


def test_bulk_restore_brings_back_documents_and_notes(auto_login_user, user, create_user):
    doc = trashed(add_doc(user))
    note = trashed(Note.objects.create(owner=user, title="Nota"))
    foreign = trashed(add_doc(create_user("otra@example.com")))
    active = add_doc(user, name="Activo")
    items = [
        {"kind": "document", "id": str(doc.pk)},
        {"kind": "note", "id": str(note.pk)},
        {"kind": "document", "id": str(foreign.pk)},  # ajeno: se ignora
        {"kind": "document", "id": str(active.pk)},  # no está en la papelera: se ignora
        {"kind": "folder", "id": str(doc.pk)},  # tipo desconocido: se ignora
    ]
    assert bulk(auto_login_user, "restore", items).status_code == 302
    assert Document.objects.filter(pk=doc.pk).exists() and Note.objects.filter(pk=note.pk).exists()
    assert Document.all_objects.get(pk=foreign.pk).deleted_at is not None


def test_bulk_delete_removes_records_and_files(
    auto_login_user, user, django_capture_on_commit_callbacks
):
    docs = [trashed(add_doc(user, name=f"D{i}")) for i in range(2)]
    names = [d.file.name for d in docs]
    storage = docs[0].file.storage
    with django_capture_on_commit_callbacks(execute=True):
        bulk(auto_login_user, "delete", [{"kind": "document", "id": str(d.pk)} for d in docs])
    assert not Document.all_objects.filter(owner=user).exists()
    assert not any(storage.exists(n) for n in names)


def test_bulk_flash_and_bad_action(auto_login_user, user, inertia_headers):
    doc = trashed(add_doc(user))
    bulk(auto_login_user, "restore", [{"kind": "document", "id": str(doc.pk)}])
    assert page(auto_login_user, inertia_headers)["flash"]["success"] == "1 elemento restaurado."
    assert bulk(auto_login_user, "explode", []).status_code == 404
