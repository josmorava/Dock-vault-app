"""La raíz del sitio y la página 404 con el diseño de la app (también en desarrollo)."""

import pytest

# --- raíz «/» ---------------------------------------------------------------


@pytest.mark.django_db
def test_root_without_session_goes_to_login(client_for):
    response = client_for().get("/")
    assert response.status_code == 302 and response["Location"] == "/login"


@pytest.mark.django_db
def test_root_with_session_goes_to_documents(client_for, user):
    response = client_for(user).get("/")
    assert response.status_code == 302 and response["Location"] == "/documents/"


@pytest.mark.django_db
def test_root_answers_head_but_not_posts(client_for):
    assert client_for().head("/").status_code == 302
    assert client_for().post("/").status_code == 405


@pytest.mark.django_db
def test_following_the_root_ends_at_the_login_page_for_a_visitor(client_for, inertia_headers):
    page = client_for().get("/", follow=True, **inertia_headers)
    assert page.status_code == 200 and page.json()["component"] == "Auth/Login"


# --- 404 con el diseño de la app (producción: handler404) ---------------------


@pytest.mark.django_db
@pytest.mark.parametrize("logged_in", [False, True])
def test_unknown_urls_show_the_app_404_in_production(client_for, user, inertia_headers, logged_in):
    page = client_for(user if logged_in else None).get("/esto-no-existe", **inertia_headers)
    assert page.status_code == 404
    data = page.json()
    assert data["component"] == "Errors/Error"
    assert data["props"]["status"] == 404 and data["props"]["title"] == "Página no encontrada"


@pytest.mark.django_db
def test_the_full_page_404_is_html_with_the_app_shell(client_for):
    page = client_for().get("/esto-no-existe")
    assert page.status_code == 404 and b'data-page="app"' in page.content
    assert b"Using the URLconf" not in page.content  # nada técnico


# --- 404 con el diseño de la app también en desarrollo (DEBUG=True) -----------


@pytest.fixture
def development(settings):
    settings.DEBUG = True
    settings.SHOW_ERROR_PAGES = True
    return settings


@pytest.mark.django_db
def test_in_development_the_app_404_replaces_the_technical_page(
    client_for, development, inertia_headers
):
    inertia = client_for().get("/esto-no-existe", **inertia_headers)
    assert inertia.status_code == 404 and inertia.json()["component"] == "Errors/Error"
    full = client_for().get("/esto-no-existe")
    assert full.status_code == 404 and b'data-page="app"' in full.content
    assert b"Using the URLconf" not in full.content


@pytest.mark.django_db
def test_in_development_a_404_raised_by_a_view_is_also_the_app_page(
    client_for, user, development, inertia_headers
):
    missing = "00000000-0000-4000-8000-000000000000"
    page = client_for(user).get(f"/documents/{missing}/", **inertia_headers)
    assert page.status_code == 404 and page.json()["component"] == "Errors/Error"


@pytest.mark.django_db
def test_the_technical_page_comes_back_when_the_switch_is_off(client_for, development):
    development.SHOW_ERROR_PAGES = False
    page = client_for().get("/esto-no-existe")
    assert page.status_code == 404 and b"Using the URLconf" in page.content


@pytest.mark.django_db
def test_in_development_other_responses_are_left_alone(client_for, user, development):
    assert client_for(user).get("/documents/").status_code == 200
    assert client_for().get("/login").status_code == 200
