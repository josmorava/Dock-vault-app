import json

import pytest
from django.conf import settings

from conftest import post_json

pytestmark = pytest.mark.django_db


def locale_of(client, headers, url="/login", **extra):
    return client.get(url, **headers, **extra).json()["props"]["locale"]


def test_default_language_is_spanish(client_for, inertia_headers):
    assert locale_of(client_for(), inertia_headers) == "es"


def test_browser_language_is_used_when_nothing_else(client_for, inertia_headers):
    assert (
        locale_of(client_for(), inertia_headers, HTTP_ACCEPT_LANGUAGE="en-US,en;q=0.9") == "en-us"
    )


def test_cookie_beats_browser_and_query_beats_cookie(client_for, inertia_headers):
    client = client_for()
    client.cookies[settings.LANGUAGE_COOKIE_NAME] = "en-us"
    assert locale_of(client, inertia_headers, HTTP_ACCEPT_LANGUAGE="es") == "en-us"
    assert client.get("/login?lang=es", **inertia_headers).json()["props"]["locale"] == "es"


def test_profile_language_beats_cookie(client_for, user, inertia_headers):
    user.language = "en-us"
    user.save()
    client = client_for(user)
    client.cookies[settings.LANGUAGE_COOKIE_NAME] = "es"
    assert client.get("/settings", **inertia_headers).json()["props"]["locale"] == "en-us"


def test_set_language_sets_cookie_profile_and_forces_reload(client_for, user):
    client = client_for(user)
    response = post_json(client, "/i18n/language", {"language": "en-us"}, HTTP_REFERER="/settings")
    assert response.status_code == 409 and response["X-Inertia-Location"] == "/settings"
    assert response.cookies[settings.LANGUAGE_COOKIE_NAME].value == "en-us"
    user.refresh_from_db()
    assert user.language == "en-us"


def test_set_language_returns_to_the_page_you_were_on_even_without_a_referer(client_for):
    # las páginas de enlaces compartidos no envían «referer»: sin `next` se acababa en el inicio
    response = post_json(client_for(), "/i18n/language", {"language": "en-us", "next": "/s/abc123"})
    assert response.status_code == 409 and response["X-Inertia-Location"] == "/s/abc123"


@pytest.mark.parametrize(
    "target", ["https://evil.example/x", "//evil.example/x", "javascript:alert(1)", "s/abc", 5]
)
def test_set_language_never_sends_you_to_another_site(client_for, target):
    response = post_json(
        client_for(), "/i18n/language", {"language": "en-us", "next": target}, HTTP_REFERER="/login"
    )
    assert response["X-Inertia-Location"] == "/login"


def test_set_language_ignores_unknown_codes(client_for):
    response = post_json(client_for(), "/i18n/language", {"language": "zz"}, HTTP_REFERER="/login")
    assert response.status_code == 302


def test_404_is_an_inertia_error_page(client_for, inertia_headers):
    response = client_for().get("/no-existe", **inertia_headers)
    assert response.status_code == 404
    data = response.json()
    assert data["component"] == "Errors/Error" and data["props"]["status"] == 404


def test_404_on_full_page_load_returns_html_with_the_page_data(client_for):
    response = client_for().get("/no-existe")
    assert response.status_code == 404
    assert b"Errors/Error" in response.content


def test_locked_page(client_for, inertia_headers):
    assert client_for().get("/locked", **inertia_headers).json()["component"] == "Errors/Locked"


def test_every_app_declares_its_locale_folder():
    names = {
        str(p).split("/apps/")[-1].split("/")[0]
        for p in settings.LOCALE_PATHS
        if "/apps/" in str(p)
    }
    assert names == set(settings.APP_LOCALES)


def test_js_catalog_packages_match_the_apps():
    assert set(settings.JS_INFO_DICT["packages"]) == {f"apps.{a}" for a in settings.APP_LOCALES}


def test_json_helper_roundtrip():
    assert json.loads(json.dumps({"ok": True}))["ok"] is True
