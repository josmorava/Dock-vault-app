"""Atajos del menú lateral: categorías y etiquetas que cada persona fija desde Ajustes → Organización."""

import pytest

from apps.documents.models import Category, Tag
from apps.documents.organization import MAX_PINNED
from conftest import post_json

pytestmark = pytest.mark.django_db


def pin(client, headers, kind, pk, pinned=True):
    return post_json(
        client, f"/settings/{kind}/{pk}/pin", {"pinned": pinned}, method="put", **headers
    )


def shared(client, headers, url="/documents/"):
    return client.get(url, **headers).json()["props"]["pinned"]


@pytest.fixture
def tag(user):
    return Tag.objects.create(owner=user, name="viaje")


def test_nothing_is_pinned_at_first(auto_login_user, inertia_headers):
    assert shared(auto_login_user, inertia_headers) == []


def test_pinning_a_category_and_a_tag_shows_them_on_every_page(
    auto_login_user, user, tag, inertia_headers
):
    health = Category.objects.get(owner=user, code="health")
    assert pin(auto_login_user, inertia_headers, "categories", health.pk).status_code in (302, 303)
    assert pin(auto_login_user, inertia_headers, "tags", tag.pk).status_code in (302, 303)
    for url in ("/documents/", "/notes/", "/settings"):
        found = shared(auto_login_user, inertia_headers, url)
        assert [(p["kind"], p["name"]) for p in found] == [("category", "Salud"), ("tag", "viaje")]
    assert found[0]["id"] == str(health.pk) and found[0]["color"] == health.color


def test_unpinning_removes_the_shortcut(auto_login_user, user, tag, inertia_headers):
    pin(auto_login_user, inertia_headers, "tags", tag.pk)
    pin(auto_login_user, inertia_headers, "tags", tag.pk, pinned=False)
    assert shared(auto_login_user, inertia_headers) == []


def test_settings_marks_what_is_pinned(auto_login_user, user, tag, inertia_headers):
    pin(auto_login_user, inertia_headers, "tags", tag.pk)
    data = auto_login_user.get("/settings?tab=organization", **inertia_headers).json()["props"]
    assert [t["pinned"] for t in data["org_tags"]] == [True]
    assert not any(c["pinned"] for c in data["org_categories"])
    assert data["pin_limit"] == MAX_PINNED


def test_there_is_a_limit_of_shortcuts(auto_login_user, user, inertia_headers):
    cats = list(Category.objects.filter(owner=user))[: MAX_PINNED + 1]
    for category in cats[:MAX_PINNED]:
        pin(auto_login_user, inertia_headers, "categories", category.pk)
    over = pin(auto_login_user, inertia_headers, "categories", cats[MAX_PINNED].pk)
    assert over.status_code in (302, 303)
    assert Category.objects.filter(owner=user, is_pinned=True).count() == MAX_PINNED
    # quitar uno deja sitio
    pin(auto_login_user, inertia_headers, "categories", cats[0].pk, pinned=False)
    pin(auto_login_user, inertia_headers, "categories", cats[MAX_PINNED].pk)
    assert Category.objects.filter(owner=user, is_pinned=True).count() == MAX_PINNED


def test_pinning_the_same_thing_twice_is_harmless(auto_login_user, user, tag, inertia_headers):
    pin(auto_login_user, inertia_headers, "tags", tag.pk)
    pin(auto_login_user, inertia_headers, "tags", tag.pk)
    assert Tag.objects.filter(owner=user, is_pinned=True).count() == 1


def test_a_bad_payload_is_rejected(auto_login_user, user, tag, inertia_headers):
    response = post_json(
        auto_login_user, f"/settings/tags/{tag.pk}/pin", {"pinned": "yes"}, method="put",
        **inertia_headers,
    )  # fmt: skip
    assert response.status_code in (302, 303)
    tag.refresh_from_db()
    assert tag.is_pinned is False


def test_other_peoples_things_cannot_be_pinned(auto_login_user, create_user, inertia_headers):
    other = create_user("otra@example.com")
    foreign = Tag.objects.create(owner=other, name="ajena")
    assert pin(auto_login_user, inertia_headers, "tags", foreign.pk).status_code == 404
    foreign_category = Category.objects.filter(owner=other).first()
    assert (
        pin(auto_login_user, inertia_headers, "categories", foreign_category.pk).status_code == 404
    )
    assert shared(auto_login_user, inertia_headers) == []


def test_each_person_sees_only_their_own_shortcuts(
    client_for, user, create_user, tag, inertia_headers
):
    other = create_user("otra@example.com")
    pin(client_for(user), inertia_headers, "tags", tag.pk)
    assert shared(client_for(other), inertia_headers) == []
