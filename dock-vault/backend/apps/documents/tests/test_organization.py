"""Ajustes → Organización: las categorías de cada persona (con candado) y sus etiquetas."""

import json
import logging

import pytest

from apps.core.storage import validate_upload
from apps.core.tests import files as f
from apps.documents import services
from apps.documents.categories import STICKER_COLORS
from apps.documents.models import Category, Document, Tag
from conftest import post_json

pytestmark = pytest.mark.django_db

MISSING = "00000000-0000-4000-8000-000000000000"


@pytest.fixture
def identity(user):
    return Category.objects.get(owner=user, code="identity")


def add_doc(owner, category, name="Doc", tags=()):
    uploaded = f.upload("a.pdf", f.pdf_bytes())
    return services.build_document(
        owner, uploaded, validate_upload(uploaded), name=name, category=category, tags=list(tags)
    )


def settings_props(client, headers):
    return client.get("/settings", **headers).json()["props"]


def flashed(client, headers):
    props = settings_props(client, headers)
    return props["flash"], props["errors"]


def create(client, headers, **body):
    return post_json(client, "/settings/categories", {"name": "Hijos", **body}, **headers)


@pytest.fixture
def own(user):
    return Category.objects.create(owner=user, name="Hijos", color=STICKER_COLORS[0])


def update(client, headers, pk, **body):
    return post_json(
        client, f"/settings/categories/{pk}", {"name": "Hijos", "color": STICKER_COLORS[0], **body},
        method="put", **headers,
    )  # fmt: skip


def lock(client, headers, pk, locked):
    return post_json(
        client, f"/settings/categories/{pk}/lock", {"locked": locked}, method="put", **headers
    )


def delete(client, headers, pk):
    return client.delete(f"/settings/categories/{pk}", **headers)


# --- lo que ve la pestaña ----------------------------------------------------


def test_settings_lists_my_categories_and_tags_with_only_my_document_counts(
    auto_login_user, user, create_user, identity, own, inertia_headers
):
    add_doc(user, identity, tags=["viaje"])
    add_doc(user, own, tags=["viaje", "casa"])
    ana = create_user("ana@example.com")
    add_doc(ana, Category.objects.get(owner=ana, code="identity"), tags=["viaje"])  # no cuenta

    props = settings_props(auto_login_user, inertia_headers)
    cats = {c["name"]: c for c in props["org_categories"]}
    assert [c["name"] for c in props["org_categories"]][:2] == ["Identidad", "Educación"]
    assert cats["Identidad"]["count"] == 1 and cats["Identidad"]["is_base"] is True
    assert cats["Identidad"]["locked"] is True  # las base vienen con el candado cerrado
    assert cats["Hijos"]["count"] == 1 and cats["Hijos"]["is_base"] is False
    assert cats["Hijos"]["locked"] is False  # las propias, abiertas
    assert props["org_categories"][-1]["name"] == "Hijos"  # las propias, al final
    assert props["org_missing_categories"] == []
    assert {t["name"]: t["count"] for t in props["org_tags"]} == {"casa": 1, "viaje": 2}
    assert props["sticker_colors"] == STICKER_COLORS


def test_other_peoples_categories_and_tags_are_not_listed(
    auto_login_user, create_user, inertia_headers
):
    ana = create_user("ana@example.com")
    Category.objects.create(owner=ana, name="De Ana")
    Tag.objects.create(owner=ana, name="de-ana")
    props = settings_props(auto_login_user, inertia_headers)
    assert "De Ana" not in [c["name"] for c in props["org_categories"]]
    assert len(props["org_categories"]) == 8 and props["org_tags"] == []


# --- crear -------------------------------------------------------------------


def test_create_a_category(auto_login_user, user, inertia_headers, caplog):
    with caplog.at_level(logging.INFO, logger="docvault"):
        response = create(
            auto_login_user, inertia_headers, name="  Mis   hijos ", color=STICKER_COLORS[2]
        )
    assert response.status_code == 302 and response["Location"] == "/settings"
    category = Category.objects.get(owner=user, name="Mis hijos")
    assert (category.color, category.code, category.is_locked) == (STICKER_COLORS[2], None, False)
    assert flashed(auto_login_user, inertia_headers)[0]["success"] == "Categoría creada."
    assert "documents :: category-create :: user=user@example.com" in caplog.text


def test_a_category_without_color_gets_the_default_one(auto_login_user, user, inertia_headers):
    create(auto_login_user, inertia_headers)
    assert Category.objects.get(owner=user, name="Hijos").color == STICKER_COLORS[-1]


@pytest.mark.parametrize(
    ("body", "field", "causa"),
    [
        ({"name": ""}, "org_category.name", "invalid_form"),
        ({"name": "   "}, "org_category.name", "invalid_form"),
        ({"name": "x" * 81}, "org_category.name", "invalid_form"),
        ({"color": "#123456"}, "org_category.color", "invalid_form"),
        ({"color": "rojo"}, "org_category.color", "invalid_form"),
        ({"name": "salud"}, "org_category.name", "duplicate_name"),  # ya tengo «Salud»
        (
            {"name": "HEALTH"},
            "org_category.name",
            "duplicate_name",
        ),  # …que también se llama «Health»
    ],
)
def test_invalid_categories_are_rejected_with_their_cause(
    auto_login_user, user, inertia_headers, caplog, body, field, causa
):
    before = Category.objects.filter(owner=user).count()
    with caplog.at_level(logging.WARNING, logger="docvault"):
        create(auto_login_user, inertia_headers, **body)
    assert Category.objects.filter(owner=user).count() == before
    flash, errors = flashed(auto_login_user, inertia_headers)
    assert flash["error"] and field in errors
    assert f"causa={causa}" in caplog.text and "documents :: category-create" in caplog.text


def test_names_are_unique_per_person_ignoring_case_but_not_across_people(
    auto_login_user, create_user, own, inertia_headers, caplog
):
    with caplog.at_level(logging.WARNING, logger="docvault"):
        create(auto_login_user, inertia_headers, name="hijos")
    assert Category.objects.filter(owner=own.owner, name__iexact="hijos").count() == 1
    assert "causa=duplicate_name" in caplog.text
    Category.objects.create(owner=create_user("ana@example.com"), name="Hijos")  # otra persona: sí


# --- renombrar y recolorear --------------------------------------------------


def test_rename_and_recolor_an_own_category(auto_login_user, own, inertia_headers, caplog):
    doc = add_doc(own.owner, own)
    with caplog.at_level(logging.INFO, logger="docvault"):
        response = update(
            auto_login_user, inertia_headers, own.pk, name="Familia", color=STICKER_COLORS[3]
        )
    assert response.status_code == 303 and response["Location"] == "/settings"
    own.refresh_from_db()
    assert (own.name, own.color) == ("Familia", STICKER_COLORS[3])
    assert Document.objects.get(pk=doc.pk).category == own
    assert "changes=name,color" in caplog.text
    assert flashed(auto_login_user, inertia_headers)[0]["success"] == "Categoría guardada."


def test_a_base_category_can_be_renamed_and_recolored_too(
    auto_login_user, identity, inertia_headers
):
    update(
        auto_login_user, inertia_headers, identity.pk, name="Mis papeles", color=STICKER_COLORS[5]
    )
    identity.refresh_from_db()
    assert (identity.name, identity.code, identity.color) == (
        "Mis papeles",
        "identity",
        STICKER_COLORS[5],
    )
    assert identity.display_name == "Mis papeles"
    names = [c["name"] for c in settings_props(auto_login_user, inertia_headers)["org_categories"]]
    assert names[0] == "Mis papeles"  # sigue ocupando su sitio de siempre


def test_a_category_can_change_only_the_case_of_its_own_name(auto_login_user, own, inertia_headers):
    update(auto_login_user, inertia_headers, own.pk, name="HIJOS")
    own.refresh_from_db()
    assert own.name == "HIJOS"


@pytest.mark.parametrize("name", ["otra", "salud", "Health"])
def test_renaming_to_a_name_already_in_use_is_rejected(
    auto_login_user, user, own, inertia_headers, caplog, name
):
    Category.objects.create(owner=user, name="Otra")
    with caplog.at_level(logging.WARNING, logger="docvault"):
        update(auto_login_user, inertia_headers, own.pk, name=name)
    own.refresh_from_db()
    assert own.name == "Hijos" and "causa=duplicate_name" in caplog.text


def test_foreign_and_unknown_categories_cannot_be_changed(
    auto_login_user, create_user, inertia_headers, caplog
):
    ana = create_user("ana@example.com")
    foreign = Category.objects.get(owner=ana, code="identity")
    with caplog.at_level(logging.WARNING, logger="docvault"):
        for pk in (foreign.pk, MISSING):
            assert update(auto_login_user, inertia_headers, pk).status_code == 404
            assert lock(auto_login_user, inertia_headers, pk, False).status_code == 404
            assert delete(auto_login_user, inertia_headers, pk).status_code == 404
    foreign.refresh_from_db()
    assert foreign.name == "Identity" and foreign.is_locked is True
    assert "causa=not_found" in caplog.text


# --- candado -----------------------------------------------------------------


def test_the_padlock_opens_and_closes(auto_login_user, identity, caplog, inertia_headers):
    assert identity.is_locked is True
    with caplog.at_level(logging.INFO, logger="docvault"):
        opened = lock(auto_login_user, inertia_headers, identity.pk, False)
    assert opened.status_code == 303 and opened["Location"] == "/settings"
    identity.refresh_from_db()
    assert identity.is_locked is False and "categoría desbloqueada" in caplog.text
    lock(auto_login_user, inertia_headers, identity.pk, True)
    identity.refresh_from_db()
    assert identity.is_locked is True
    assert (
        flashed(auto_login_user, inertia_headers)[0]["success"] is False
    )  # sin aviso: se ve en el candado


@pytest.mark.parametrize("value", ["si", 1, None, "true"])
def test_the_padlock_only_accepts_true_or_false(auto_login_user, identity, inertia_headers, value):
    post_json(
        auto_login_user, f"/settings/categories/{identity.pk}/lock", {"locked": value},
        method="put", **inertia_headers,
    )  # fmt: skip
    identity.refresh_from_db()
    assert identity.is_locked is True
    assert flashed(auto_login_user, inertia_headers)[0]["error"]


# --- eliminar ----------------------------------------------------------------


def test_delete_an_empty_unlocked_category(auto_login_user, own, inertia_headers, caplog):
    with caplog.at_level(logging.INFO, logger="docvault"):
        response = delete(auto_login_user, inertia_headers, own.pk)
    assert response.status_code == 303 and response["Location"] == "/settings"
    assert not Category.objects.filter(pk=own.pk).exists()
    assert flashed(auto_login_user, inertia_headers)[0]["success"] == "Categoría eliminada."
    assert "documents :: category-delete" in caplog.text


def test_a_locked_category_cannot_be_deleted_until_unlocked(
    auto_login_user, identity, inertia_headers, caplog
):
    with caplog.at_level(logging.WARNING, logger="docvault"):
        delete(auto_login_user, inertia_headers, identity.pk)
    assert Category.objects.filter(pk=identity.pk).exists() and "causa=locked" in caplog.text
    flash = flashed(auto_login_user, inertia_headers)[0]["error"]
    assert flash == "Esta categoría está bloqueada. Desbloquéala para eliminarla."
    lock(auto_login_user, inertia_headers, identity.pk, False)
    assert delete(auto_login_user, inertia_headers, identity.pk).status_code == 303
    assert not Category.objects.filter(pk=identity.pk).exists()


def test_a_deleted_base_category_can_be_restored_and_leaves_others_alone(
    auto_login_user, user, create_user, identity, inertia_headers
):
    ana = create_user("ana@example.com")
    lock(auto_login_user, inertia_headers, identity.pk, False)
    delete(auto_login_user, inertia_headers, identity.pk)
    props = settings_props(auto_login_user, inertia_headers)
    assert [m["code"] for m in props["org_missing_categories"]] == ["identity"]
    assert props["org_missing_categories"][0]["name"] == "Identidad"
    assert "Identidad" not in [c["name"] for c in props["org_categories"]]
    assert Category.objects.filter(owner=ana, code="identity").exists()  # la de otra persona sigue
    assert (
        settings_props(auto_login_user, inertia_headers)["org_categories"][0]["name"] == "Educación"
    )


@pytest.mark.parametrize(
    ("n", "message"),
    [
        (1, "Tiene 1 documento; muévelo a otra categoría primero."),
        (2, "Tiene 2 documentos; muévelos a otra categoría primero."),
    ],
)
def test_a_category_with_documents_is_not_deleted_even_when_unlocked(
    auto_login_user, user, own, inertia_headers, caplog, n, message
):
    for i in range(n):
        add_doc(user, own, f"Doc {i}")
    with caplog.at_level(logging.WARNING, logger="docvault"):
        delete(auto_login_user, inertia_headers, own.pk)
    assert Category.objects.filter(pk=own.pk).exists() and Document.objects.count() == n
    assert flashed(auto_login_user, inertia_headers)[0]["error"] == message
    assert "causa=has_documents" in caplog.text and f"documents={n}" in caplog.text


# --- restaurar las base ------------------------------------------------------


def restore(client, headers, **body):
    return post_json(client, "/settings/categories/restore", body, **headers)


def remove_base(client, headers, user, *codes):
    for code in codes:
        category = Category.objects.get(owner=user, code=code)
        lock(client, headers, category.pk, False)
        delete(client, headers, category.pk)


def test_restore_one_base_category(auto_login_user, user, inertia_headers, caplog):
    remove_base(auto_login_user, inertia_headers, user, "vehicles", "housing")
    with caplog.at_level(logging.INFO, logger="docvault"):
        response = restore(auto_login_user, inertia_headers, code="vehicles")
    assert response.status_code == 302 and response["Location"] == "/settings"
    restored = Category.objects.get(owner=user, code="vehicles")
    assert (
        restored.is_locked is True and restored.name == "Vehicles"
    )  # vuelve con el candado cerrado
    assert not Category.objects.filter(owner=user, code="housing").exists()
    assert flashed(auto_login_user, inertia_headers)[0]["success"] == "Categoría restaurada."
    assert "documents :: category-restore" in caplog.text


def test_restore_all_base_categories(auto_login_user, user, inertia_headers):
    remove_base(auto_login_user, inertia_headers, user, "vehicles", "housing", "legal")
    restore(auto_login_user, inertia_headers)
    assert Category.objects.filter(owner=user).count() == 8
    assert flashed(auto_login_user, inertia_headers)[0]["success"] == "3 categorías restauradas."


def test_restoring_with_nothing_missing_is_rejected(auto_login_user, inertia_headers, caplog):
    with caplog.at_level(logging.WARNING, logger="docvault"):
        restore(auto_login_user, inertia_headers)
    assert "causa=nothing_to_restore" in caplog.text
    assert flashed(auto_login_user, inertia_headers)[0]["error"] == "No hay nada que restaurar."


@pytest.mark.parametrize("code", ["nope", 7, ["legal"], ""])
def test_restoring_an_unknown_code_is_rejected(auto_login_user, user, inertia_headers, code):
    remove_base(auto_login_user, inertia_headers, user, "legal")
    restore(auto_login_user, inertia_headers, code=code)
    assert not Category.objects.filter(owner=user, code="legal").exists()
    assert flashed(auto_login_user, inertia_headers)[0]["error"]


def test_restoring_is_refused_if_another_category_took_the_name(
    auto_login_user, user, inertia_headers, caplog
):
    remove_base(auto_login_user, inertia_headers, user, "legal")
    Category.objects.create(owner=user, name="Legal")  # una propia con el mismo nombre
    with caplog.at_level(logging.WARNING, logger="docvault"):
        restore(auto_login_user, inertia_headers, code="legal")
    assert not Category.objects.filter(owner=user, code="legal").exists()
    assert "causa=duplicate_name" in caplog.text


# --- etiquetas ---------------------------------------------------------------


def rename_tag(client, headers, pk, name):
    return post_json(client, f"/settings/tags/{pk}", {"name": name}, method="put", **headers)


def test_rename_a_tag_and_its_documents_follow(
    auto_login_user, user, identity, inertia_headers, caplog
):
    add_doc(user, identity, tags=["viaje"])
    tag = Tag.objects.get(owner=user)
    with caplog.at_level(logging.INFO, logger="docvault"):
        response = rename_tag(auto_login_user, inertia_headers, tag.pk, "  Vacaciones   2026 ")
    assert response.status_code == 303 and response["Location"] == "/settings"
    assert Document.objects.get().tags.get().name == "Vacaciones 2026"
    assert flashed(auto_login_user, inertia_headers)[0]["success"] == "Etiqueta guardada."
    assert "documents :: tag-update" in caplog.text and "old=viaje" in caplog.text


def test_a_tag_can_change_only_its_case(auto_login_user, user, inertia_headers):
    tag = Tag.objects.create(owner=user, name="viaje")
    rename_tag(auto_login_user, inertia_headers, tag.pk, "Viaje")
    tag.refresh_from_db()
    assert tag.name == "Viaje"


@pytest.mark.parametrize("name", ["", "   ", "x" * 51])
def test_invalid_tag_names_are_rejected(auto_login_user, user, inertia_headers, name):
    tag = Tag.objects.create(owner=user, name="viaje")
    rename_tag(auto_login_user, inertia_headers, tag.pk, name)
    tag.refresh_from_db()
    assert tag.name == "viaje"
    assert "org_tag.name" in flashed(auto_login_user, inertia_headers)[1]


def test_renaming_a_tag_to_an_existing_one_is_rejected(
    auto_login_user, user, inertia_headers, caplog
):
    Tag.objects.create(owner=user, name="casa")
    tag = Tag.objects.create(owner=user, name="viaje")
    with caplog.at_level(logging.WARNING, logger="docvault"):
        rename_tag(auto_login_user, inertia_headers, tag.pk, "CASA")
    tag.refresh_from_db()
    assert tag.name == "viaje" and "causa=duplicate_name" in caplog.text
    assert "org_tag.name" in flashed(auto_login_user, inertia_headers)[1]


def test_deleting_a_tag_removes_it_from_the_documents_but_keeps_them(
    auto_login_user, user, identity, inertia_headers, caplog
):
    add_doc(user, identity, "Uno", tags=["viaje", "casa"])
    add_doc(user, identity, "Dos", tags=["viaje"])
    tag = Tag.objects.get(owner=user, name="viaje")
    with caplog.at_level(logging.INFO, logger="docvault"):
        response = auto_login_user.delete(f"/settings/tags/{tag.pk}", **inertia_headers)
    assert response.status_code == 303
    assert Document.objects.count() == 2 and not Tag.objects.filter(pk=tag.pk).exists()
    assert sorted(t.name for d in Document.objects.all() for t in d.tags.all()) == ["casa"]
    assert flashed(auto_login_user, inertia_headers)[0]["success"] == "Etiqueta eliminada."
    assert "documents :: tag-delete" in caplog.text and "documents=2" in caplog.text


def test_someone_elses_tag_cannot_be_changed_or_deleted(
    auto_login_user, create_user, inertia_headers
):
    tag = Tag.objects.create(owner=create_user("ana@example.com"), name="de-ana")
    assert rename_tag(auto_login_user, inertia_headers, tag.pk, "mia").status_code == 404
    assert auto_login_user.delete(f"/settings/tags/{tag.pk}", **inertia_headers).status_code == 404
    tag.refresh_from_db()
    assert tag.name == "de-ana"


# --- acceso ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("post", "/settings/categories"),
        ("post", "/settings/categories/restore"),
        ("put", f"/settings/categories/{MISSING}"),
        ("put", f"/settings/categories/{MISSING}/lock"),
        ("delete", f"/settings/categories/{MISSING}"),
        ("put", f"/settings/tags/{MISSING}"),
        ("delete", f"/settings/tags/{MISSING}"),
    ],
)
def test_anonymous_users_are_sent_to_login(client_for, method, path):
    response = getattr(client_for(), method)(path)
    assert response.status_code == 302 and response["Location"].startswith("/login")


@pytest.mark.parametrize("path", [f"/settings/categories/{MISSING}", f"/settings/tags/{MISSING}"])
def test_unknown_ids_are_404(auto_login_user, inertia_headers, path):
    assert auto_login_user.delete(path, **inertia_headers).status_code == 404


def test_a_body_that_is_not_json_is_a_400(auto_login_user, own):
    for path in (f"/settings/categories/{own.pk}", f"/settings/categories/{own.pk}/lock"):
        response = auto_login_user.put(path, data="no es json", content_type="application/json")
        assert response.status_code == 400


def test_delete_unused_tags_keeps_the_used_ones_and_other_peoples(
    auto_login_user, user, identity, create_user, inertia_headers
):
    """Spec 02 R11: «Borrar las que no se usan»."""
    add_doc(user, identity, tags=["usada"])  # la crea el servicio, como al subir
    Tag.objects.create(owner=user, name="suelta")
    Tag.objects.create(owner=user, name="otra suelta")
    stranger = create_user("otro@example.com")
    theirs = Tag.objects.create(owner=stranger, name="ajena")
    response = auto_login_user.delete(
        "/settings/tags/unused", HTTP_REFERER="http://testserver/settings?tab=organization"
    )
    assert response["Location"] == "http://testserver/settings?tab=organization"
    assert list(Tag.objects.filter(owner=user).values_list("name", flat=True)) == ["usada"]
    assert Tag.objects.filter(pk=theirs.pk).exists()
    assert "2" in flashed(auto_login_user, inertia_headers)[0]["success"]
    assert auto_login_user.post("/settings/tags/unused").status_code == 405


def move_and_delete(client, pk, move_to):
    return client.delete(
        f"/settings/categories/{pk}",
        data=json.dumps({"move_to": str(move_to)}),
        content_type="application/json",
    )


def test_deleting_a_category_can_move_its_documents_first(
    auto_login_user, user, own, identity, inertia_headers, caplog
):
    """Spec 02 R15: «Mover sus documentos a…» y borrar en un paso."""
    docs = [add_doc(user, own, name=f"D{i}") for i in range(2)]
    with caplog.at_level(logging.INFO, logger="docvault"):
        move_and_delete(auto_login_user, own.pk, identity.pk)
    assert not Category.objects.filter(pk=own.pk).exists()
    assert {d.category_id for d in Document.objects.filter(pk__in=[d.pk for d in docs])} == {
        identity.pk
    }
    assert "moved=2" in caplog.text
    assert "2" in flashed(auto_login_user, inertia_headers)[0]["success"]


@pytest.mark.parametrize("target", ["itself", "stranger", "garbage"])
def test_moving_to_an_invalid_category_keeps_everything(
    auto_login_user, user, own, create_user, target
):
    doc = add_doc(user, own)
    move_to = {
        "itself": own.pk,
        "stranger": Category.objects.filter(owner=create_user("otro@example.com")).first().pk,
        "garbage": "no-es-un-uuid",
    }[target]
    move_and_delete(auto_login_user, own.pk, move_to)
    assert Category.objects.filter(pk=own.pk).exists()
    doc.refresh_from_db()
    assert doc.category_id == own.pk


def test_a_locked_category_is_not_deleted_even_when_moving(auto_login_user, user, identity, own):
    add_doc(user, identity)
    move_and_delete(auto_login_user, identity.pk, own.pk)  # las base nacen bloqueadas
    assert Category.objects.filter(pk=identity.pk).exists()
