"""La versión de Inertia cambia con el catálogo de traducciones: una pestaña vieja recarga sola (y no ve inglés)."""

import json

import pytest

pytestmark = pytest.mark.django_db


@pytest.fixture
def catalog(settings, tmp_path):
    settings.BASE_DIR = tmp_path

    def write(name):
        (tmp_path / "translation-stats.json").write_text(
            json.dumps({"file": name, "publicPath": "/static/js"})
        )

    return write


def visit(client, version=None):
    headers = {"HTTP_X_INERTIA": "true"}
    if version is not None:
        headers["HTTP_X_INERTIA_VERSION"] = version
    return client.get("/settings", **headers)


def test_a_tab_with_the_old_catalog_reloads(auto_login_user, catalog):
    catalog("translation-aaa.js")
    current = visit(auto_login_user).json()["version"]
    assert current.endswith("-translation-aaa.js")
    assert visit(auto_login_user, current).status_code == 200

    catalog("translation-bbb.js")  # `make translations` generó un catálogo nuevo
    stale = visit(auto_login_user, current)
    assert stale.status_code == 409 and stale["X-Inertia-Location"].endswith("/settings")
