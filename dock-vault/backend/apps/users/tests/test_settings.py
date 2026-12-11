import pytest

from apps.users.models import User
from conftest import post_json

pytestmark = pytest.mark.django_db


def flash(client, inertia_headers):
    return client.get("/settings", **inertia_headers).json()["props"]


def test_profile_updates_name_language_and_theme(auto_login_user, user, inertia_headers):
    response = post_json(
        auto_login_user,
        "/settings/profile",
        {"name": " Ana ", "language": "en-us", "theme": "dark"},
        method="put",
        **inertia_headers,
    )
    assert response.status_code == 303
    user.refresh_from_db()
    assert (user.name, user.language, user.dark_mode_preference) == ("Ana", "en-us", "dark")


def test_profile_rejects_unknown_language(auto_login_user, inertia_headers):
    post_json(auto_login_user, "/settings/profile", {"language": "xx"}, method="put")
    assert "language" in flash(auto_login_user, inertia_headers)["errors"]


def test_email_change_needs_the_current_password(auto_login_user, user, inertia_headers):
    post_json(
        auto_login_user,
        "/settings/email",
        {"email": "new@example.com", "current_password": "wrong"},
        method="put",
    )
    props = flash(auto_login_user, inertia_headers)
    assert "email_change.current_password" in props["errors"]
    user.refresh_from_db()
    assert user.email == "user@example.com"


def test_email_change_rejects_duplicates_ignoring_case(
    auto_login_user, create_user, test_password, inertia_headers
):
    create_user("taken@example.com")
    post_json(
        auto_login_user,
        "/settings/email",
        {"email": "TAKEN@example.com", "current_password": test_password},
        method="put",
    )
    assert "email_change.email" in flash(auto_login_user, inertia_headers)["errors"]


def test_email_change_success(auto_login_user, user, test_password):
    post_json(
        auto_login_user,
        "/settings/email",
        {"email": "new@example.com", "current_password": test_password},
        method="put",
    )
    user.refresh_from_db()
    assert user.email == "user@example.com"  # sigue valiendo el actual hasta confirmar
    assert user.pending_email == "new@example.com"


def test_password_change_keeps_the_session(auto_login_user, user, test_password, inertia_headers):
    response = post_json(
        auto_login_user,
        "/settings/password",
        {
            "current_password": test_password,
            "new_password": "Another.Pass-9876",
            "new_password_confirmation": "Another.Pass-9876",
        },
        method="put",
        **inertia_headers,
    )
    assert response.status_code == 303
    user.refresh_from_db()
    assert user.check_password("Another.Pass-9876")
    assert auto_login_user.get("/settings").status_code == 200  # sigue con sesión


def test_password_change_validations(auto_login_user, test_password, inertia_headers):
    post_json(
        auto_login_user,
        "/settings/password",
        {
            "current_password": test_password,
            "new_password": "12345678",
            "new_password_confirmation": "other",
        },
        method="put",
    )
    errors = flash(auto_login_user, inertia_headers)["errors"]
    assert "password_change.new_password_confirmation" in errors


def test_session_timeout_bounds(auto_login_user, user, inertia_headers):
    post_json(auto_login_user, "/settings/session", {"session_timeout_minutes": 1}, method="put")
    assert "session.session_timeout_minutes" in flash(auto_login_user, inertia_headers)["errors"]
    post_json(auto_login_user, "/settings/session", {"session_timeout_minutes": 60}, method="put")
    user.refresh_from_db()
    assert user.session_timeout_minutes == 60


def test_only_admins_create_users(client_for, user, admin_user):
    payload = {"name": "N", "email": "nuevo@example.com", "password": "Strong.Pass-4321"}
    assert post_json(client_for(user), "/settings/users", payload).status_code == 403
    assert post_json(client_for(admin_user), "/settings/users", payload).status_code == 302
    assert User.objects.filter(email="nuevo@example.com").exists()


def test_settings_page_lists_users_only_for_admins(client_for, user, admin_user, inertia_headers):
    assert "users" not in client_for(user).get("/settings", **inertia_headers).json()["props"]
    assert (
        len(client_for(admin_user).get("/settings", **inertia_headers).json()["props"]["users"])
        == 2
    )


@pytest.mark.parametrize(
    "referer, expected",
    [
        ("http://testserver/settings?tab=security", "http://testserver/settings?tab=security"),
        ("http://evil.example.com/settings?tab=security", "/settings"),  # otro sitio: no
        ("http://testserver/documents/", "/settings"),  # otra página: a Ajustes
        (None, "/settings"),
    ],
)
def test_settings_actions_return_to_the_same_tab(auto_login_user, referer, expected):
    """guardar en una pestaña vuelve a esa pestaña (`?tab=`), también con errores."""
    extra = {"HTTP_REFERER": referer} if referer else {}
    ok = post_json(
        auto_login_user, "/settings/session", {"session_timeout_minutes": 45}, method="put", **extra
    )
    assert ok["Location"] == expected
    bad = post_json(
        auto_login_user, "/settings/session", {"session_timeout_minutes": 1}, method="put", **extra
    )
    assert bad["Location"] == expected


@pytest.mark.parametrize("name", ["", "   "])
def test_name_is_required_when_creating_a_user(client_for, admin_user, inertia_headers, name):
    admin = client_for(admin_user)
    payload = {"name": name, "email": "sin-nombre@example.com", "password": "Strong.Pass-4321"}
    assert post_json(admin, "/settings/users", payload).status_code == 302
    assert not User.objects.filter(email="sin-nombre@example.com").exists()
    assert "new_user.name" in flash(admin, inertia_headers)["errors"]
    payload.pop("name")
    post_json(admin, "/settings/users", payload)
    assert not User.objects.filter(email="sin-nombre@example.com").exists()


@pytest.mark.parametrize("name", ["", "   "])
def test_name_is_required_in_the_profile(auto_login_user, user, inertia_headers, name):
    before = user.name
    post_json(auto_login_user, "/settings/profile", {"name": name}, method="put")
    assert "name" in flash(auto_login_user, inertia_headers)["errors"]
    user.refresh_from_db()
    assert user.name == before
