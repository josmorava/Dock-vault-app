"""Inicio (solo administradores): resumen de la cuenta, lo que está por vencer y lo último hecho."""

from datetime import timedelta

import pytest

from apps.core.dates import today
from apps.core.storage import validate_upload
from apps.core.tests import files as f
from apps.documents import services
from apps.documents.models import Category
from apps.notes.models import Note
from apps.users.models import Activity

pytestmark = pytest.mark.django_db


def add_doc(owner, name, expires=None, code="identity"):
    uploaded = f.upload("p.png", f.png_bytes())
    doc = services.build_document(
        owner,
        uploaded,
        validate_upload(uploaded),
        name=name,
        category=Category.objects.get(owner=owner, code=code),
        tags=[],
    )
    if expires is not None:
        doc.expiration_date = expires
        doc.save()
    return doc


@pytest.fixture
def user(admin_user):
    """Estas pruebas miran el Inicio, que es del administrador."""
    return admin_user


def props(client, headers):
    page = client.get("/home/", **headers).json()
    assert page["component"] == "Home/Index"
    return page["props"]


def test_requires_login(client_for):
    assert client_for().get("/home/").status_code == 302


def test_regular_accounts_go_straight_to_their_documents(client_for, create_user):
    regular = create_user("normal@example.com")
    response = client_for(regular).get("/home/")
    assert response.status_code == 302 and response["Location"] == "/documents/"


def test_an_empty_account_shows_empty_lists(auto_login_user, inertia_headers):
    data = props(auto_login_user, inertia_headers)
    assert data["counts"] == {"documents": 0, "notes": 0}
    assert data["expiring"] == [] and data["latest_documents"] == []


def test_counts_storage_and_latest(auto_login_user, user, inertia_headers):
    a = add_doc(user, "A")
    add_doc(user, "B")
    data = props(auto_login_user, inertia_headers)
    assert data["counts"]["documents"] == 2
    assert data["storage"]["bytes"] >= a.file_size * 2
    assert data["storage"]["plan_bytes"] > 0
    assert [d["name"] for d in data["latest_documents"]] == ["B", "A"]


def test_expiring_lists_the_most_urgent_first_with_days_left(
    auto_login_user, user, inertia_headers
):
    add_doc(user, "Lejos", today() + timedelta(days=200))
    add_doc(user, "Pronto", today() + timedelta(days=10))
    add_doc(user, "Vencido", today() - timedelta(days=3))
    add_doc(user, "Sin fecha")
    data = props(auto_login_user, inertia_headers)
    assert [d["name"] for d in data["expiring"]] == ["Vencido", "Pronto"]
    assert [d["days_left"] for d in data["expiring"]] == [-3, 10]
    assert [d["expiry_status"] for d in data["expiring"]] == ["expired", "soon"]
    assert data["expiring_total"] == 2


def test_expiring_notes_are_listed_too(auto_login_user, user, inertia_headers):
    Note.objects.create(owner=user, title="Renovar", due_date=today() + timedelta(days=5))
    Note.objects.create(owner=user, title="Lejos", due_date=today() + timedelta(days=300))
    Note.objects.create(owner=user, title="Sin fecha")
    data = props(auto_login_user, inertia_headers)
    assert [n["title"] for n in data["expiring_notes"]] == ["Renovar"]
    assert data["expiring_notes"][0]["days_left"] == 5
    assert data["expiring_notes_total"] == 1


def test_never_shows_other_accounts_data(auto_login_user, create_user, inertia_headers):
    add_doc(create_user("otra@example.com"), "Ajeno", today() + timedelta(days=1))
    data = props(auto_login_user, inertia_headers)
    assert data["counts"]["documents"] == 0 and data["expiring"] == []


def test_the_activity_is_the_users_own(auto_login_user, user, create_user, inertia_headers):
    Activity.objects.all().delete()
    Activity.objects.create(owner=user, action="login")
    Activity.objects.create(owner=create_user("otra@example.com"), action="login")
    assert len(props(auto_login_user, inertia_headers)["activity"]) == 1
