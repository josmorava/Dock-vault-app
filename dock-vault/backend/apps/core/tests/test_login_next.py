"""Si caduca la sesión en mitad de una acción, tras volver a entrar no debe haber un 405."""

from urllib.parse import parse_qs, urlsplit

import pytest

DOC = "00000000-0000-4000-8000-000000000001"


def location(response):
    parts = urlsplit(response["Location"])
    return parts.path, parse_qs(parts.query)


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("post", f"/documents/{DOC}/favorite"),
        ("post", f"/documents/{DOC}/replace"),
        ("put", f"/documents/{DOC}/"),
        ("delete", f"/documents/{DOC}/"),
        ("post", "/settings/categories"),
    ],
)
def test_an_expired_action_returns_to_the_page_the_user_was_on(client_for, method, path):
    referer = f"http://testserver/documents/{DOC}/"
    response = getattr(client_for(), method)(path, HTTP_REFERER=referer)
    assert response.status_code == 302
    assert location(response) == ("/login", {"next": [f"/documents/{DOC}/"]})


@pytest.mark.django_db
def test_the_filters_of_the_page_are_kept(client_for):
    response = client_for().post(
        f"/documents/{DOC}/favorite", HTTP_REFERER="http://testserver/documents/?q=ced&sort=name"
    )
    assert location(response) == ("/login", {"next": ["/documents/?q=ced&sort=name"]})


@pytest.mark.django_db
@pytest.mark.parametrize(
    "referer",
    [
        "",  # sin cabecera
        "http://malo.example/documents/",  # otro sitio
        "//malo.example/x",
        "javascript:alert(1)",
        "http://testserver/login",  # ya estaba en el login
        "http://testserver/login?next=/documents/",
    ],
)
def test_without_a_trustworthy_page_next_is_dropped(client_for, referer):
    extra = {"HTTP_REFERER": referer} if referer else {}
    response = client_for().post(f"/documents/{DOC}/favorite", **extra)
    assert location(response) == ("/login", {})


@pytest.mark.django_db
def test_a_normal_page_visit_keeps_its_own_next(client_for):
    response = client_for().get("/documents/?q=a")
    assert location(response) == ("/login", {"next": ["/documents/?q=a"]})


@pytest.mark.django_db
def test_other_redirects_are_not_touched(client_for, user, test_password):
    from conftest import post_json

    response = post_json(client_for(), "/login", {"email": user.email, "password": test_password})
    assert response["Location"] == "/documents/"
