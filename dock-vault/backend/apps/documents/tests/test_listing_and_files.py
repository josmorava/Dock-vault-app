import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from apps.core.storage import validate_upload
from apps.core.tests import files as f
from apps.documents import services
from apps.documents.management.commands.seed_demo import DEMO_NOTES
from apps.documents.models import Category, Document
from apps.notes.models import Note

pytestmark = pytest.mark.django_db


@pytest.fixture
def identity(user):
    return Category.objects.get(owner=user, code="identity")


def add_doc(owner, category, name, data=None, filename="a.pdf"):
    uploaded = f.upload(filename, data or f.pdf_bytes())
    return services.build_document(
        owner, uploaded, validate_upload(uploaded), name=name, category=category, tags=[]
    )


PARTIAL = {
    "HTTP_X_INERTIA_PARTIAL_DATA": "documents,pagination",
    "HTTP_X_INERTIA_PARTIAL_COMPONENT": "Documents/Index",
}


def props_of(client, headers, query="", partial=False):
    extra = PARTIAL if partial else {}
    return client.get(f"/documents/{query}", **headers, **extra).json()


def test_list_shows_15_per_load_and_reports_if_there_are_more(
    auto_login_user, user, identity, inertia_headers
):
    for n in range(20):
        add_doc(user, identity, f"Doc {n:02d}")
    first = props_of(auto_login_user, inertia_headers)
    assert len(first["props"]["documents"]) == 15
    assert first["props"]["pagination"] == {
        "page": 1,
        "page_size": 15,
        "total": 20,
        "has_next": True,
    }
    second = props_of(auto_login_user, inertia_headers, "?page=2", partial=True)
    assert len(second["props"]["documents"]) == 5
    assert second["props"]["pagination"]["has_next"] is False
    names = [d["name"] for d in first["props"]["documents"]] + [
        d["name"] for d in second["props"]["documents"]
    ]
    assert len(set(names)) == 20  # sin repetidos ni huecos entre cargas


def test_documents_prop_is_mergeable_for_the_load_more_button(
    auto_login_user, user, identity, inertia_headers
):
    add_doc(user, identity, "Uno")
    assert "documents" in props_of(auto_login_user, inertia_headers)["mergeProps"]


def test_bad_page_numbers_fall_back_to_the_first(auto_login_user, user, identity, inertia_headers):
    add_doc(user, identity, "Uno")
    for query in ("?page=abc", "?page=0", "?page=-3"):
        assert (
            props_of(auto_login_user, inertia_headers, query, partial=True)["props"]["pagination"][
                "page"
            ]
            == 1
        )


def test_a_full_load_on_page_2_brings_both_pages_back(
    auto_login_user, user, identity, inertia_headers
):
    """Spec 02 R2: recargar o «Volver a Documentos» con `?page=2` vuelve a mostrar lo ya cargado."""
    for n in range(20):
        add_doc(user, identity, f"Doc {n:02d}")
    props = props_of(auto_login_user, inertia_headers, "?page=2")["props"]
    assert props["pagination"]["page"] == 2 and len(props["documents"]) == 20
    assert props["pagination"]["has_next"] is False


def test_a_full_load_never_brings_more_than_the_page_limit(
    auto_login_user, user, identity, inertia_headers, monkeypatch
):
    from apps.core import pagination

    monkeypatch.setattr(pagination, "MAX_PAGES", 1)
    for n in range(20):
        add_doc(user, identity, f"Doc {n:02d}")
    props = props_of(auto_login_user, inertia_headers, "?page=99")["props"]
    assert props["pagination"]["page"] == 1 and len(props["documents"]) == 15


def test_list_exposes_categories_and_tag_suggestions(
    auto_login_user, user, identity, inertia_headers
):
    props = props_of(auto_login_user, inertia_headers)["props"]
    assert len(props["categories"]) == 8
    assert {c["name"] for c in props["categories"]} >= {"Identidad", "Salud"}  # traducidas
    assert props["tag_suggestions"] == []


def test_categories_come_in_the_usual_order_with_own_ones_last(
    auto_login_user, user, create_user, inertia_headers
):
    Category.objects.create(owner=user, name="Zapatos", color="#DADDE0")
    Category.objects.create(owner=user, name="Abuelos", color="#DADDE0")
    Category.objects.create(owner=create_user("otro@example.com"), name="Ajena", color="#DADDE0")
    names = [c["name"] for c in props_of(auto_login_user, inertia_headers)["props"]["categories"]]
    assert names[0] == "Identidad" and names[7] == "Otros"
    assert names[8:] == ["Abuelos", "Zapatos"]  # las de otro usuario no aparecen


def test_thumbnail_is_served_only_to_its_owner(client_for, create_user, identity):
    ana, luis = create_user("ana@example.com"), create_user("luis@example.com")
    doc = add_doc(ana, identity, "Pasaporte")
    url = f"/documents/{doc.id}/thumbnail"

    ok = client_for(ana).get(url)
    assert ok.status_code == 200 and ok["Content-Type"] == "image/jpeg"
    assert ok["Cache-Control"] == "private, no-store" and ok["X-Content-Type-Options"] == "nosniff"
    assert b"".join(ok.streaming_content)[:2] == b"\xff\xd8"  # un JPEG de verdad

    assert client_for(luis).get(url).status_code == 404  # ajeno: igual que si no existiera
    anonymous = client_for().get(url)
    assert anonymous.status_code == 302 and anonymous["Location"].startswith("/login")


def test_document_without_thumbnail_returns_404(auto_login_user, user, identity):
    doc = add_doc(user, identity, "Contrato", f.ooxml_bytes("docx"), "c.docx")
    assert auto_login_user.get(f"/documents/{doc.id}/thumbnail").status_code == 404


def test_serialized_document_has_what_the_cards_need(
    auto_login_user, user, identity, inertia_headers
):
    doc = add_doc(user, identity, "Pasaporte")
    item = props_of(auto_login_user, inertia_headers)["props"]["documents"][0]
    assert (
        item["id"] == str(doc.id) and item["extension"] == "PDF" and item["has_thumbnail"] is True
    )
    assert item["category"]["name"] == "Identidad" and item["expiry_status"] is None


def test_seed_demo_creates_documents_and_is_idempotent(settings, capsys):
    settings.DEBUG = True
    call_command("seed_demo", "--email", "demo@example.com", "--password", "Demo.Pass-2026")
    docs = Document.objects.filter(owner__email="demo@example.com")
    assert docs.count() >= 20
    assert not docs.filter(thumbnail="").exists()  # también Word y Excel traen vista previa
    statuses = {d.expiration_date is not None for d in docs}
    assert statuses == {True, False} and docs.filter(is_favorite=True).exists()
    notes = Note.objects.filter(owner__email="demo@example.com")
    assert notes.count() > 15  # más de una página, para ver «Cargar más»
    assert notes.filter(content="").exists() and notes.filter(content__contains="\n").exists()
    call_command("seed_demo", "--email", "demo@example.com")
    assert Document.objects.filter(owner__email="demo@example.com").count() == docs.count()
    assert notes.count() == len(DEMO_NOTES)  # sin duplicar
    call_command("seed_demo", "--email", "demo@example.com", "--reset")
    assert notes.count() == len(DEMO_NOTES)  # --reset las recrea, no las suma


def test_seed_demo_refuses_to_run_in_production(settings):
    settings.DEBUG = False
    with pytest.raises(CommandError):
        call_command("seed_demo")
