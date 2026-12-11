"""La URL del admin es secreta: `/admin/` no existe y solo se entra por la cadena del entorno."""

import importlib

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.urls import clear_url_caches, reverse

from config.admin_url import DEV_DEFAULT, resolve_admin_url_path

SECRET = "9f2c4a7e1b6d3085a4c7e2f19b3d6a80"  # 32 caracteres hexadecimales


# --- validación del valor ----------------------------------------------------


def test_in_development_it_defaults_to_admin_and_respects_a_value():
    assert resolve_admin_url_path("", debug=True) == DEV_DEFAULT == "admin"
    assert resolve_admin_url_path(None, debug=True) == "admin"
    assert resolve_admin_url_path("mi-panel", debug=True) == "mi-panel"


def test_slashes_and_spaces_around_the_value_are_ignored():
    assert resolve_admin_url_path(f"  /{SECRET}/ ", debug=False) == SECRET


@pytest.mark.parametrize("raw", ["", None, "   ", "/"])
def test_in_production_it_is_required(raw):
    with pytest.raises(ImproperlyConfigured, match="DJANGO_ADMIN_URL_PATH"):
        resolve_admin_url_path(raw, debug=False)


@pytest.mark.parametrize(
    "raw",
    [
        "admin",  # la de siempre
        "a1b2c3",  # hexadecimal pero demasiado corta
        "g" * 32,  # largo pero no hexadecimal
        "9f2c4a7e1b6d3085-a4c7e2f1",  # con un guion
        "a" * 65,  # demasiado larga
    ],
)
def test_in_production_it_must_be_a_long_hexadecimal_string(raw):
    with pytest.raises(ImproperlyConfigured, match="hexadecimal"):
        resolve_admin_url_path(raw, debug=False)


@pytest.mark.parametrize("raw", ["a/b", "con espacio", "ñandú", "../x"])
def test_a_value_that_is_not_a_single_url_segment_is_rejected_everywhere(raw):
    for debug in (True, False):
        with pytest.raises(ImproperlyConfigured):
            resolve_admin_url_path(raw, debug=debug)


@pytest.mark.parametrize("length", [16, 32, 64])
def test_valid_production_lengths(length):
    value = ("0123456789abcdef" * 4)[:length]
    assert resolve_admin_url_path(value, debug=False) == value


# --- cableado de la URL -------------------------------------------------------


@pytest.fixture
def secret_admin(settings):
    """Monta el admin en una URL secreta (hay que recargar las rutas: se arman al importar)."""

    def reload_urls():
        clear_url_caches()
        importlib.reload(importlib.import_module("config.urls"))

    settings.ADMIN_URL_PATH = SECRET
    reload_urls()
    yield SECRET
    settings.ADMIN_URL_PATH = DEV_DEFAULT
    reload_urls()


@pytest.mark.django_db
def test_the_admin_only_answers_on_the_secret_url(client, secret_admin):
    assert reverse("admin:index") == f"/{SECRET}/"
    assert client.get("/admin/").status_code == 404
    assert client.get("/admin/login/").status_code == 404
    assert client.get(f"/{SECRET}/login/").status_code == 200
    anonymous = client.get(f"/{SECRET}/")
    assert anonymous.status_code == 302 and anonymous["Location"].startswith(f"/{SECRET}/login/")


@pytest.mark.django_db
def test_a_superuser_gets_into_the_secret_admin(client, create_user, secret_admin):
    client.force_login(create_user("root@example.com", is_staff=True, is_superuser=True))
    assert client.get(f"/{SECRET}/").status_code == 200
    assert client.get("/admin/").status_code == 404


def test_the_default_url_is_admin_in_this_test_environment(client):
    assert reverse("admin:index") == "/admin/"
