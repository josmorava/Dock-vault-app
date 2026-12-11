import pytest
from django.core.files.base import ContentFile

from apps.documents.models import Category, Document

pytestmark = pytest.mark.django_db


def mine(user):
    return Category.objects.get(owner=user, code="identity")


@pytest.fixture
def category(user):
    return mine(user)


def make_doc(owner, category, name):
    doc = Document(owner=owner, name=name, category=category)
    doc.file.save(f"{name}.pdf", ContentFile(b"%PDF-1.4"), save=True)
    return doc


def test_each_user_only_sees_their_own_documents(client_for, create_user, inertia_headers):
    ana, luis = create_user("ana@example.com"), create_user("luis@example.com")
    make_doc(ana, mine(ana), "Pasaporte")
    make_doc(luis, mine(luis), "Cédula")
    names = [
        d["name"]
        for d in client_for(ana).get("/documents/", **inertia_headers).json()["props"]["documents"]
    ]
    assert names == ["Pasaporte"]


def test_search_ignores_case_and_accents(client_for, user, category, inertia_headers):
    make_doc(user, category, "Cédula de identidad")
    make_doc(user, category, "Pasaporte")
    docs = (
        client_for(user).get("/documents/?q=CEDULA", **inertia_headers).json()["props"]["documents"]
    )
    assert [d["name"] for d in docs] == ["Cédula de identidad"]


def test_notes_are_isolated_too(client_for, create_user, inertia_headers):
    from apps.notes.models import Note

    ana, luis = create_user("ana@example.com"), create_user("luis@example.com")
    Note.objects.create(owner=ana, title="Mía")
    Note.objects.create(owner=luis, title="Ajena")
    notes = client_for(ana).get("/notes/", **inertia_headers).json()["props"]["notes"]
    assert [n["title"] for n in notes] == ["Mía"]
