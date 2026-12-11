"""Búsqueda, filtros, orden y reinicio de la lista."""

from datetime import date, timedelta

import pytest

from apps.core.storage import validate_upload
from apps.core.tests import files as f
from apps.documents import services
from apps.documents.models import Category, Document, Tag

pytestmark = pytest.mark.django_db

PARTIAL = {
    "HTTP_X_INERTIA_PARTIAL_DATA": "documents,pagination,filters",
    "HTTP_X_INERTIA_PARTIAL_COMPONENT": "Documents/Index",
}
TODAY = date.today()


@pytest.fixture
def identity(user):
    return Category.objects.get(owner=user, code="identity")


@pytest.fixture
def health(user):
    return Category.objects.get(owner=user, code="health")


def add_doc(
    owner, category, name, *, tags=(), note="", filename="a.pdf", days=None, favorite=False
):
    uploaded = f.upload(filename, f.pdf_bytes())
    doc = services.build_document(
        owner,
        uploaded,
        validate_upload(uploaded),
        name=name,
        category=category,
        tags=list(tags),
        note=note,
        expiration_date=None if days is None else TODAY + timedelta(days=days),
    )
    if favorite:
        Document.objects.filter(pk=doc.pk).update(is_favorite=True)
    return doc


def listing(client, headers, query="", **extra):
    return client.get(f"/documents/{query}", **headers, **extra).json()


def names(client, headers, query=""):
    return [d["name"] for d in listing(client, headers, query)["props"]["documents"]]


@pytest.fixture
def library(user, identity, health):
    """Cinco documentos con de todo un poco."""
    return {
        "pasaporte": add_doc(
            user, identity, "Pasaporte", tags=["viaje"], note="Renovar", days=200, favorite=True
        ),
        "cedula": add_doc(user, identity, "Cédula de Juan", tags=["oficial"], days=-3),
        "seguro": add_doc(
            user, health, "Seguro médico", tags=["viaje", "salud"], filename="póliza.pdf", days=30
        ),
        "recibo": add_doc(user, health, "recibo luz", note="Pagado en SEPTIEMBRE", days=31),
        "foto": add_doc(user, identity, "Foto carnet", favorite=True),
    }


# --- búsqueda --------------------------------------------------------------


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("cedula", ["Cédula de Juan"]),  # sin acentos
        ("CÉDULA", ["Cédula de Juan"]),  # mayúsculas y acentos
        ("septiembre", ["recibo luz"]),  # dentro de la nota, sin distinguir mayúsculas
        ("poliza", ["Seguro médico"]),  # nombre del archivo
        ("salud", ["Seguro médico"]),  # etiqueta
        ("  pasaporte  ", ["Pasaporte"]),  # espacios alrededor
        ("zzz", []),
    ],
)
def test_search_ignores_case_and_accents(
    auto_login_user, library, inertia_headers, query, expected
):
    assert names(auto_login_user, inertia_headers, f"?q={query}") == expected


def test_a_tag_shared_by_two_documents_does_not_duplicate_results(
    auto_login_user, library, inertia_headers
):
    assert sorted(names(auto_login_user, inertia_headers, "?q=viaje")) == [
        "Pasaporte",
        "Seguro médico",
    ]


def test_very_long_searches_are_cut_not_rejected(auto_login_user, library, inertia_headers):
    response = auto_login_user.get(f"/documents/?q={'a' * 5000}", **inertia_headers)
    assert response.status_code == 200
    assert len(response.json()["props"]["filters"]["q"]) == 100


# --- filtros ---------------------------------------------------------------


def test_filter_by_category(auto_login_user, library, health, inertia_headers):
    found = names(auto_login_user, inertia_headers, f"?category={health.id}")
    assert sorted(found) == ["Seguro médico", "recibo luz"]


def test_filter_by_tag(auto_login_user, user, library, inertia_headers):
    tag = Tag.objects.get(owner=user, name="oficial")
    assert names(auto_login_user, inertia_headers, f"?tag={tag.id}") == ["Cédula de Juan"]


@pytest.mark.parametrize("param", ["category", "tag"])
@pytest.mark.parametrize("value", ["no-es-uuid", "123", "", "%00"])
def test_a_malformed_id_in_the_url_is_ignored_not_a_500(
    auto_login_user, library, inertia_headers, param, value
):
    response = auto_login_user.get(f"/documents/?{param}={value}", **inertia_headers)
    assert response.status_code == 200
    assert len(response.json()["props"]["documents"]) == 5  # como si no se hubiera filtrado
    assert response.json()["props"]["filters"][param] == ""


def test_filter_favorites(auto_login_user, library, inertia_headers):
    assert sorted(names(auto_login_user, inertia_headers, "?favorite=1")) == [
        "Foto carnet",
        "Pasaporte",
    ]


def test_expiring_means_within_30_days_or_already_expired(
    auto_login_user, library, inertia_headers
):
    found = names(auto_login_user, inertia_headers, "?expiring=1&sort=expiration")
    # vencido hace 3 días, vence en 30 (límite incluido); no entran los de 31, 200 días ni sin fecha
    assert found == ["Cédula de Juan", "Seguro médico"]


def test_filters_combine(auto_login_user, library, identity, inertia_headers):
    found = names(auto_login_user, inertia_headers, f"?category={identity.id}&favorite=1&q=pasa")
    assert found == ["Pasaporte"]
    assert names(auto_login_user, inertia_headers, f"?category={identity.id}&expiring=1") == [
        "Cédula de Juan"
    ]


def test_filters_never_show_other_peoples_documents(
    auto_login_user, create_user, library, identity, inertia_headers
):
    ana = create_user("ana@example.com")
    add_doc(ana, identity, "Pasaporte de Ana", tags=["viaje"], days=1, favorite=True)
    tag = Tag.objects.get(owner=ana, name="viaje")
    for query in ("", "?q=pasaporte", "?favorite=1", "?expiring=1", f"?tag={tag.id}"):
        assert "Pasaporte de Ana" not in names(auto_login_user, inertia_headers, query)
    assert names(auto_login_user, inertia_headers, f"?tag={tag.id}") == []


# --- orden -----------------------------------------------------------------


def test_default_order_is_newest_first(auto_login_user, library, inertia_headers):
    assert names(auto_login_user, inertia_headers)[0] == "Foto carnet"
    assert names(auto_login_user, inertia_headers, "?sort=recent")[0] == "Foto carnet"


def test_sort_by_size_puts_the_heaviest_first(auto_login_user, library, user, inertia_headers):
    from apps.documents.models import Document

    Document.objects.filter(owner=user, name="Seguro médico").update(file_size=9_000_000)
    Document.objects.filter(owner=user, name="Pasaporte").update(file_size=5_000_000)
    found = names(auto_login_user, inertia_headers, "?sort=size")
    assert found[:2] == ["Seguro médico", "Pasaporte"]


def test_sort_by_name_ignores_case(auto_login_user, library, inertia_headers):
    assert names(auto_login_user, inertia_headers, "?sort=name") == [
        "Cédula de Juan",
        "Foto carnet",
        "Pasaporte",
        "recibo luz",
        "Seguro médico",
    ]


def test_sort_by_name_follows_the_spanish_alphabet_not_the_bytes(
    auto_login_user, user, identity, inertia_headers
):
    for name in ("Zeta", "Contrato", "Cédula", "Álvaro", "Póliza", "Poder", "ñandú", "Nube"):
        add_doc(user, identity, name)
    assert names(auto_login_user, inertia_headers, "?sort=name") == [
        "Álvaro",
        "Cédula",
        "Contrato",
        "Nube",
        "ñandú",  # la «ñ» va después de la «n», como en el diccionario
        "Poder",
        "Póliza",
        "Zeta",
    ]


def test_sort_by_expiration_puts_documents_without_date_last(
    auto_login_user, library, inertia_headers
):
    assert names(auto_login_user, inertia_headers, "?sort=expiration") == [
        "Cédula de Juan",
        "Seguro médico",
        "recibo luz",
        "Pasaporte",
        "Foto carnet",
    ]


def test_an_unknown_sort_falls_back_to_recent(auto_login_user, library, inertia_headers):
    response = auto_login_user.get("/documents/?sort=drop-table", **inertia_headers)
    assert response.status_code == 200
    assert response.json()["props"]["filters"]["sort"] == "recent"


# --- lo que recibe la interfaz ---------------------------------------------


def test_the_filters_are_echoed_normalized(auto_login_user, library, health, inertia_headers):
    props = listing(
        auto_login_user,
        inertia_headers,
        f"?q=%20luz%20&category={health.id}&favorite=true&expiring=1&sort=name&view=list",
    )["props"]
    assert props["filters"] == {
        "q": "luz",
        "category": str(health.id),
        "tag": "",
        "favorite": True,
        "expiring": True,
        "sort": "name",
    }


def test_the_total_counts_what_matches_not_everything(auto_login_user, library, inertia_headers):
    props = listing(auto_login_user, inertia_headers, "?favorite=1")["props"]
    assert props["pagination"]["total"] == 2 and props["pagination"]["has_next"] is False


def test_tags_come_with_their_document_counts(auto_login_user, library, inertia_headers):
    tags = {
        t["name"]: t["count"] for t in listing(auto_login_user, inertia_headers)["props"]["tags"]
    }
    assert tags == {"oficial": 1, "salud": 1, "viaje": 2}


def test_load_more_keeps_the_filters(auto_login_user, user, identity, health, inertia_headers):
    for n in range(20):
        add_doc(user, identity, f"Factura {n:02d}", note="gastos")
    for n in range(5):
        add_doc(user, health, f"Otro {n}")
    first = listing(auto_login_user, inertia_headers, "?q=gastos&sort=name")["props"]
    assert len(first["documents"]) == 15 and first["pagination"]["total"] == 20
    second = listing(auto_login_user, inertia_headers, "?q=gastos&sort=name&page=2", **PARTIAL)
    docs = second["props"]["documents"]
    assert [d["name"] for d in docs] == [f"Factura {n:02d}" for n in range(15, 20)]
    assert second["props"]["pagination"]["has_next"] is False


def test_filtering_resets_the_accumulated_list_load_more_does_not(
    auto_login_user, library, inertia_headers
):
    """`X-Inertia-Reset` hace que el navegador reemplace la lista en lugar de añadir a la que ya tiene."""
    append = listing(auto_login_user, inertia_headers, "?page=2", **PARTIAL)
    assert "documents" in append["mergeProps"]
    assert "documents.id" in append["matchPropsOn"]  # un repetido reemplaza al anterior
    reset = listing(
        auto_login_user, inertia_headers, "?q=pasa", **PARTIAL, HTTP_X_INERTIA_RESET="documents"
    )
    assert "documents" not in reset.get("mergeProps", [])
