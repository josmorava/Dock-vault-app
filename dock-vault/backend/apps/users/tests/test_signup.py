import pytest
from django.core.cache import cache

from apps.core.models import SiteSettings
from apps.users.models import User
from conftest import post_json

pytestmark = pytest.mark.django_db

GOOD = {
    "name": "Carla Gómez",
    "email": "carla@example.com",
    "password": "Blue#Vault47",
    "accept_terms": True,
}


@pytest.fixture(autouse=True)
def open_signup(settings):
    settings.ALLOW_SIGNUP = True
    cache.clear()


def put_json(client, path, payload):
    return client.put(path, data=payload, content_type="application/json")


def test_register_page_is_the_login_component_on_the_register_side(client_for, inertia_headers):
    data = client_for().get("/register", **inertia_headers).json()
    assert data["component"] == "Auth/Login"
    assert data["props"]["side"] == "register" and data["props"]["allow_signup"] is True


def test_login_page_tells_whether_signup_is_open(client_for, inertia_headers, settings):
    assert client_for().get("/login", **inertia_headers).json()["props"]["allow_signup"] is True
    settings.ALLOW_SIGNUP = False
    assert client_for().get("/login", **inertia_headers).json()["props"]["allow_signup"] is False


def test_closed_by_the_server_setting_register_is_404(client_for, settings):
    settings.ALLOW_SIGNUP = False
    client = client_for()
    assert client.get("/register").status_code == 404
    assert post_json(client, "/register", GOOD).status_code == 404
    assert not User.objects.filter(email=GOOD["email"]).exists()


def test_paused_by_the_admin_register_is_404_even_if_the_server_allows_it(client_for):
    row = SiteSettings.load()
    row.signup_paused = True
    row.save()
    client = client_for()
    assert client.get("/register").status_code == 404
    assert post_json(client, "/register", GOOD).status_code == 404


def test_register_creates_the_account_signs_in_and_goes_to_documents(client_for):
    client = client_for()
    response = post_json(client, "/register", GOOD)
    assert response.status_code == 302 and response["Location"] == "/verify-email"
    user = User.objects.get(email="carla@example.com")
    assert user.name == "Carla Gómez" and user.username == user.email and not user.is_admin
    assert user.check_password(GOOD["password"]) and user.language == "es"
    assert not user.email_verified and user.terms_version == "2026-12-11"
    assert client.get("/verify-email").status_code == 200  # ya hay sesión, a la espera de confirmar
    assert user.activity.filter(action="signed_up").exists()


@pytest.mark.parametrize("missing", ["name", "email", "password"])
def test_register_requires_every_field(client_for, inertia_headers, missing):
    client = client_for()
    payload = {**GOOD, missing: "   " if missing == "name" else ""}
    response = post_json(client, "/register", payload)
    assert response.status_code == 302 and response["Location"] == "/register"
    assert (
        f"register.{missing}"
        in client.get("/register", **inertia_headers).json()["props"]["errors"]
    )
    assert not User.objects.filter(email=GOOD["email"]).exists()


@pytest.mark.parametrize(
    "password", ["Co#1a", "sinnumero#Abc", "SINMINUSCULA#1", "sinmayuscula#1", "SinSimbolo1234"]
)
def test_register_enforces_the_password_rules(client_for, inertia_headers, password):
    client = client_for()
    post_json(client, "/register", {**GOOD, "password": password})
    errors = client.get("/register", **inertia_headers).json()["props"]["errors"]
    assert "register.password" in errors
    assert not User.objects.filter(email=GOOD["email"]).exists()


def test_register_rejects_an_email_already_registered_in_any_case(
    client_for, inertia_headers, create_user
):
    create_user(email="Carla@Example.com")
    client = client_for()
    post_json(client, "/register", GOOD)
    assert "register.email" in client.get("/register", **inertia_headers).json()["props"]["errors"]
    assert User.objects.filter(email__iexact="carla@example.com").count() == 1


def test_register_is_limited_per_ip(client_for, settings):
    settings.SIGNUP_MAX_PER_IP = 2
    client = client_for()
    for n in range(2):
        post_json(client_for(), "/register", {**GOOD, "email": f"p{n}@example.com"})
    response = post_json(client, "/register", {**GOOD, "email": "otra@example.com"})
    assert response.status_code == 302 and response["Location"] == "/register"
    assert not User.objects.filter(email="otra@example.com").exists()


def test_register_uses_the_page_language(client_for, settings):
    client = client_for()
    client.cookies[settings.LANGUAGE_COOKIE_NAME] = "en-us"
    post_json(client, "/register", GOOD)
    assert User.objects.get(email=GOOD["email"]).language == "en-us"


def test_a_signed_in_user_is_sent_to_documents(client_for, user):
    client = client_for(user)
    assert client.get("/register").status_code == 302


# --- Interruptor del administrador -----------------------------------------------------


def test_admin_sees_the_signup_state_in_settings(client_for, admin_user, inertia_headers):
    props = client_for(admin_user).get("/settings", **inertia_headers).json()["props"]
    assert props["signup"] == {"server": True, "paused": False, "open": True}


def test_members_do_not_get_the_signup_state(client_for, user, inertia_headers):
    assert "signup" not in client_for(user).get("/settings", **inertia_headers).json()["props"]


def test_admin_can_pause_and_resume(client_for, admin_user, inertia_headers):
    client = client_for(admin_user)
    assert put_json(client, "/settings/signup", {"paused": True}).status_code == 302
    assert SiteSettings.load().signup_paused is True
    assert client_for().get("/register").status_code == 404
    assert admin_user.activity.filter(action="signup_paused").exists()
    put_json(client, "/settings/signup", {"paused": False})
    assert SiteSettings.load().signup_paused is False
    assert client_for().get("/register").status_code == 200


def test_resuming_does_not_open_what_the_server_keeps_closed(
    client_for, admin_user, settings, inertia_headers
):
    settings.ALLOW_SIGNUP = False
    client = client_for(admin_user)
    put_json(client, "/settings/signup", {"paused": False})
    props = client.get("/settings", **inertia_headers).json()["props"]
    assert props["signup"] == {"server": False, "paused": False, "open": False}
    assert client_for().get("/register").status_code == 404


def test_members_cannot_pause(client_for, user):
    assert put_json(client_for(user), "/settings/signup", {"paused": True}).status_code == 403
    assert SiteSettings.load().signup_paused is False


def test_signup_switch_needs_a_boolean(client_for, admin_user):
    response = put_json(client_for(admin_user), "/settings/signup", {})
    assert response.status_code == 302 and SiteSettings.load().signup_paused is False
