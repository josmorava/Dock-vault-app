from datetime import timedelta

import pytest
from django.core.files.base import ContentFile
from django.utils import timezone

from apps.documents.models import Category, Document, ShareLink
from conftest import post_json

pytestmark = pytest.mark.django_db


@pytest.fixture
def doc(user):
    category = Category.objects.get(owner=user, code="identity")
    item = Document(
        owner=user, name="Pasaporte", category=category, file_type="application/pdf", file_size=8
    )
    item.file.save("pasaporte.pdf", ContentFile(b"%PDF-1.4"), save=True)
    return item


def create(client, doc, **payload):
    payload = {"expires": "24h", "max_downloads": 0, "password": "", **payload}
    response = post_json(client, f"/documents/{doc.pk}/shares", payload)
    assert response.status_code == 302
    return response


def token_from(client):
    path = client.session["new_share_url"]["path"]
    return path.rsplit("/", 1)[1]


def unlock(client, token, password=""):
    return post_json(client, f"/s/{token}/unlock", {"password": password})


def props_of(client, token):
    response = client.get(f"/s/{token}", HTTP_X_INERTIA="true", HTTP_X_INERTIA_VERSION=_version())
    assert response.status_code == 200
    return response.json()["props"]


def test_anyone_can_open_the_page_and_download_without_a_session(client_for, user, doc):
    owner = client_for(user)
    create(owner, doc)
    token = token_from(owner)
    visitor = client_for()
    props = props_of(visitor, token)
    assert props["available"] and props["locked"] is False
    assert props["name"] == "Pasaporte" and props["preview"] == "pdf" and props["has_back"] is False
    file = visitor.get(f"/s/{token}/file")
    assert file.status_code == 200 and b"".join(file.streaming_content) == b"%PDF-1.4"
    assert "attachment" in file["Content-Disposition"]
    assert file["X-Robots-Tag"].startswith("noindex") and file["Cache-Control"] == "no-store"
    assert user.activity.filter(action="share_used").exists()


def _version():
    from django.conf import settings

    return settings.INERTIA_VERSION


def test_the_document_is_shown_inline_without_counting_as_a_download(client_for, user, doc):
    owner = client_for(user)
    create(owner, doc, max_downloads=1)
    token = token_from(owner)
    visitor = client_for()
    for _n in range(3):
        view = visitor.get(f"/s/{token}/view")
        assert view.status_code == 200 and b"".join(view.streaming_content) == b"%PDF-1.4"
        assert view["Content-Disposition"].startswith("inline")
        assert view["X-Frame-Options"] == "SAMEORIGIN" and view["Cache-Control"] == "no-store"
    assert ShareLink.objects.get().downloads == 0
    assert not user.activity.filter(action="share_used").exists()


def test_a_photo_with_a_back_side_is_flippable_on_the_public_page(client_for, user, doc):
    doc.file_type = "image/png"
    doc.back.save("reverso.jpg", ContentFile(b"\xff\xd8jpg"), save=False)
    doc.save()
    owner = client_for(user)
    create(owner, doc)
    token = token_from(owner)
    visitor = client_for()
    props = props_of(visitor, token)
    assert props["preview"] == "image" and props["has_back"] is True
    back = visitor.get(f"/s/{token}/back")
    assert back.status_code == 200 and back["Content-Type"] == "image/jpeg"
    assert back["Content-Disposition"].startswith("inline")
    assert visitor.get(f"/s/{token}/back?download=1")["Content-Disposition"].startswith(
        "attachment"
    )


def test_a_file_without_preview_only_offers_the_download(client_for, user, doc):
    doc.file_type = "application/vnd.ms-excel"
    doc.save()
    owner = client_for(user)
    create(owner, doc)
    token = token_from(owner)
    visitor = client_for()
    assert props_of(visitor, token)["preview"] is None
    assert visitor.get(f"/s/{token}/view").status_code == 404
    assert visitor.get(f"/s/{token}/back").status_code == 404
    assert visitor.get(f"/s/{token}/file").status_code == 200


def test_a_password_protected_link_shows_nothing_until_unlocked(client_for, user, doc):
    owner = client_for(user)
    create(owner, doc, password="clave-secreta")
    token = token_from(owner)
    visitor = client_for()
    locked = props_of(visitor, token)
    assert locked["locked"] is True and locked["has_password"] is True and "preview" not in locked
    for path in ("view", "back", "file"):
        assert visitor.get(f"/s/{token}/{path}").status_code == 404
    assert unlock(visitor, token, "mal").status_code == 302
    assert visitor.get(f"/s/{token}/view").status_code == 404
    assert ShareLink.objects.get().downloads == 0
    ok = unlock(visitor, token, "clave-secreta")
    assert ok.status_code == 302 and ok["Location"] == f"/s/{token}"
    cookie = ok.cookies["dv_share"]
    assert cookie["httponly"] and cookie["path"] == f"/s/{token}"
    assert props_of(visitor, token)["locked"] is False
    assert visitor.get(f"/s/{token}/view").status_code == 200
    assert visitor.get(f"/s/{token}/file").status_code == 200


def test_the_unlock_cookie_of_another_link_does_not_open_this_one(client_for, user, doc):
    owner = client_for(user)
    create(owner, doc, password="uno")
    first = token_from(owner)
    create(owner, doc, password="dos")
    second = token_from(owner)
    visitor = client_for()
    assert unlock(visitor, first, "uno").status_code == 302
    visitor.cookies["dv_share"] = visitor.cookies[
        "dv_share"
    ].value  # la misma cookie, enviada a otro enlace
    assert visitor.get(f"/s/{second}/view").status_code == 404
    visitor.cookies["dv_share"] = "forged"
    assert visitor.get(f"/s/{first}/view").status_code == 404


def test_a_single_download_link_dies_after_one_use(client_for, user, doc):
    owner = client_for(user)
    create(owner, doc, max_downloads=1)
    token = token_from(owner)
    assert client_for().get(f"/s/{token}/file").status_code == 200
    assert client_for().get(f"/s/{token}/file").status_code == 404
    assert (
        client_for().get(f"/s/{token}/view").status_code == 404
    )  # sin descargas, el enlace ya no vale
    assert props_of(client_for(), token)["available"] is False


def test_expired_links_do_not_work(client_for, user, doc):
    owner = client_for(user)
    create(owner, doc)
    ShareLink.objects.update(expires_at=timezone.now() - timedelta(minutes=1))
    assert props_of(client_for(), token_from(owner))["available"] is False


def test_revoking_kills_the_link(client_for, user, doc):
    owner = client_for(user)
    create(owner, doc)
    token = token_from(owner)
    link = ShareLink.objects.get()
    assert owner.delete(f"/documents/{doc.pk}/shares/{link.pk}").status_code == 302
    assert props_of(client_for(), token)["available"] is False
    assert user.activity.filter(action="share_revoked").exists()


def test_a_trashed_document_kills_its_links(client_for, user, doc):
    owner = client_for(user)
    create(owner, doc)
    token = token_from(owner)
    doc.deleted_at = timezone.now()
    doc.save()
    assert props_of(client_for(), token)["available"] is False


def test_someone_elses_document_cannot_be_shared(client_for, create_user, doc):
    other = client_for(create_user("otro@example.com"))
    response = post_json(other, f"/documents/{doc.pk}/shares", {"expires": "1h"})
    assert response.status_code == 404 and not ShareLink.objects.exists()


def test_only_the_owner_can_revoke(client_for, user, create_user, doc):
    owner = client_for(user)
    create(owner, doc)
    link = ShareLink.objects.get()
    assert (
        client_for(create_user("otro@example.com"))
        .delete(f"/documents/{doc.pk}/shares/{link.pk}")
        .status_code
        == 404
    )
    assert ShareLink.objects.get().revoked_at is None


def test_invalid_options_are_rejected(client_for, user, doc):
    client = client_for(user)
    post_json(client, f"/documents/{doc.pk}/shares", {"expires": "forever"})
    post_json(client, f"/documents/{doc.pk}/shares", {"expires": "1h", "max_downloads": 99})
    assert not ShareLink.objects.exists()


def test_unknown_token_is_unavailable_not_an_error(client_for):
    assert (
        client_for()
        .get("/s/unknown", HTTP_X_INERTIA="true", HTTP_X_INERTIA_VERSION=_version())
        .json()["props"]["available"]
        is False
    )


def test_attempts_are_limited(client_for, user, doc):
    owner = client_for(user)
    create(owner, doc, password="x")
    token = token_from(owner)
    visitor = client_for()
    for _n in range(25):
        unlock(visitor, token, "mal")
    unlock(visitor, token, "x")  # bloqueado aunque acierte
    assert visitor.get(f"/s/{token}/view").status_code == 404


def test_a_pending_unverified_user_may_still_use_share_pages(client_for, user, doc):
    owner = client_for(user)
    create(owner, doc)
    token = token_from(owner)
    unverified = client_for()
    assert unverified.get(f"/s/{token}").status_code == 200
