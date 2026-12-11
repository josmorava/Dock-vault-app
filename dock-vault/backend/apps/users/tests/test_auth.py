import time

import pytest
from django.conf import settings

from conftest import post_json

pytestmark = pytest.mark.django_db


def page(response):
    return response.json()


def test_login_page_renders_inertia_component(client_for, inertia_headers):
    data = page(client_for().get("/login", **inertia_headers))
    assert data["component"] == "Auth/Login"
    assert data["props"]["flash"] == {"success": False, "error": False, "undo": False}
    assert data["props"]["auth"]["user"] is None
    assert data["props"]["locale"] == "es"


def test_login_success_redirects_to_documents(client_for, user, test_password):
    client = client_for()
    response = post_json(client, "/login", {"email": user.email, "password": test_password})
    assert response.status_code == 302 and response["Location"] == "/documents/"
    assert "last_activity" in client.session


def test_login_wrong_password_flashes_error_and_redirects_to_login(
    client_for, user, inertia_headers
):
    client = client_for()
    response = post_json(client, "/login", {"email": user.email, "password": "nope"})
    assert response.status_code == 302 and response["Location"] == "/login"
    data = page(client.get("/login", **inertia_headers))
    assert (
        data["props"]["flash"]["error"] == "Credenciales inválidas."
        or data["props"]["flash"]["error"]
    )
    # un segundo GET ya no repite el mensaje (flash de un solo uso)
    assert page(client.get("/login", **inertia_headers))["props"]["flash"]["error"] is False


def test_login_validation_errors_are_per_field(client_for, inertia_headers):
    client = client_for()
    post_json(client, "/login", {"email": "no-es-email", "password": ""})
    props = page(client.get("/login", **inertia_headers))["props"]
    assert "email" in props["errors"] and "password" in props["errors"]


def test_login_requires_json_body(client_for):
    response = client_for().post("/login", data="x=1", content_type="application/json")
    assert response.status_code == 400


def test_five_failures_lock_the_account_out(client_for, user, test_password):
    client = client_for()
    for _ in range(5):
        post_json(client, "/login", {"email": user.email, "password": "bad"})
    response = post_json(client, "/login", {"email": user.email, "password": test_password})
    assert response.status_code == 302 and response["Location"] == "/locked"


def test_lockout_is_per_user_not_global(client_for, create_user, test_password):
    victim, other = create_user("victim@example.com"), create_user("other@example.com")
    client = client_for()
    for _ in range(5):
        post_json(client, "/login", {"email": victim.email, "password": "bad"})
    response = post_json(client_for(), "/login", {"email": other.email, "password": test_password})
    assert response["Location"] == "/documents/"


def test_anonymous_is_sent_to_login(client_for):
    for url in ("/documents/", "/notes/", "/settings"):
        response = client_for().get(url)
        assert response.status_code == 302 and response["Location"].startswith("/login")


def test_next_param_only_allows_local_urls(client_for, user, test_password):
    client = client_for()
    response = post_json(
        client,
        "/login?next=https://evil.example/x",
        {"email": user.email, "password": test_password},
    )
    assert response["Location"] == "/documents/"


def test_logout(auto_login_user):
    assert auto_login_user.post("/logout")["Location"] == "/login"
    assert auto_login_user.get("/documents/")["Location"].startswith("/login")


def test_session_expires_after_inactivity(client_for, user, inertia_headers):
    user.session_timeout_minutes = 5
    user.save()
    client = client_for(user)
    session = client.session
    session["last_activity"] = time.time() - 10 * 60
    session.save()
    response = client.get("/documents/", **inertia_headers)
    assert response.status_code == 302 and response["Location"] == "/login"
    assert page(client.get("/login", **inertia_headers))["props"]["flash"]["error"]


def test_activity_is_refreshed_at_most_once_per_minute(client_for, user):
    client = client_for(user)
    first = client.session["last_activity"]
    client.get("/documents/")
    assert client.session["last_activity"] == first  # menos de 60 s: no se reescribe
    session = client.session
    session["last_activity"] = time.time() - settings.SESSION_ACTIVITY_UPDATE_SECONDS - 5
    session.save()
    client.get("/documents/")
    assert client.session["last_activity"] > time.time() - 5


def test_login_in_another_language_forces_a_full_reload(client_for, user, test_password):
    """La página de login estaba en español pero el perfil es inglés: 409 + X-Inertia-Location y cookie."""
    user.language = "en-us"
    user.save()
    response = post_json(client_for(), "/login", {"email": user.email, "password": test_password})
    assert response.status_code == 409
    assert response["X-Inertia-Location"].endswith("/documents/")
    assert response.cookies["user_language"].value == "en-us"


def test_login_in_the_same_language_is_a_normal_redirect(client_for, user, test_password):
    user.language = "en-us"
    user.save()
    response = post_json(
        client_for(), "/login?lang=en-us", {"email": user.email, "password": test_password}
    )
    assert response.status_code == 302
