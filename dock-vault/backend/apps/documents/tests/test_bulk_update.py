"""Edición en lote desde la selección múltiple: categoría y etiquetas para varios documentos."""

import pytest

from apps.documents.models import Category, Document, Tag
from apps.documents.tests.test_bulk_trash import add_doc, flash
from apps.users.models import Activity
from conftest import post_json

pytestmark = pytest.mark.django_db


def send(client, ids, **body):
    return post_json(client, "/documents/bulk-update", {"ids": [str(i) for i in ids], **body})


def test_changes_the_category_of_the_selected_documents(auto_login_user, user, inertia_headers):
    a, b, keep = add_doc(user, "A"), add_doc(user, "B"), add_doc(user, "Sigue")
    target = Category.objects.get(owner=user, code="health")
    assert send(auto_login_user, [a.pk, b.pk], category=str(target.pk)).status_code == 302
    assert Document.objects.get(pk=a.pk).category == target
    assert Document.objects.get(pk=b.pk).category == target
    assert Document.objects.get(pk=keep.pk).category.code == "identity"
    assert flash(auto_login_user, inertia_headers)["success"] == "2 documentos actualizados."
    assert Activity.objects.filter(owner=user, action="document_edited").count() == 2


def test_adds_tags_without_removing_the_existing_ones(auto_login_user, user):
    doc = add_doc(user, "A")
    doc.tags.set([Tag.objects.create(owner=user, name="viejo")])
    send(auto_login_user, [doc.pk], add_tags=["Viaje", "viejo"])
    assert sorted(t.name for t in doc.tags.all()) == ["Viaje", "viejo"]
    assert Tag.objects.filter(owner=user, name__iexact="viejo").count() == 1


def test_a_category_of_another_account_is_refused(
    auto_login_user, create_user, user, inertia_headers
):
    doc = add_doc(user, "A")
    other = Category.objects.filter(owner=create_user("otra@example.com")).first()
    send(auto_login_user, [doc.pk], category=str(other.pk))
    assert Document.objects.get(pk=doc.pk).category.code == "identity"
    assert flash(auto_login_user, inertia_headers)["error"] == "Elige una categoría válida."


def test_someone_elses_documents_are_ignored(auto_login_user, create_user, user):
    mine = add_doc(user, "Mío")
    theirs = add_doc(create_user("otra@example.com"), "Ajeno")
    target = Category.objects.get(owner=user, code="health")
    send(auto_login_user, [mine.pk, theirs.pk], category=str(target.pk))
    assert Document.objects.get(pk=theirs.pk).category.code == "identity"
    assert Document.objects.get(pk=mine.pk).category == target


def test_nothing_to_change_or_nothing_selected_is_rejected(auto_login_user, user, inertia_headers):
    doc = add_doc(user, "A")
    send(auto_login_user, [doc.pk])
    assert "error" in flash(auto_login_user, inertia_headers)
    send(auto_login_user, [], add_tags=["x"])
    assert not Tag.objects.filter(owner=user, name="x").exists()
