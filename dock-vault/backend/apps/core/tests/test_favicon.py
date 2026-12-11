"""Iconos de la app: favicon, iconos de pantalla de inicio y manifiesto."""

import re
from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.staticfiles import finders
from PIL import Image

MASTER_CANDIDATES = (
    Path(settings.BASE_DIR).parent / "frontend" / "src" / "assets" / "brand" / "logo.svg",
    Path("/frontend/src/assets/brand/logo.svg"),
)
MASTER = next((p for p in MASTER_CANDIDATES if p.exists()), None)


def find(name):
    path = finders.find(f"favicon/{name}")
    assert path, f"falta static/favicon/{name}"
    return Path(path)


@pytest.fixture
def shell(client, db):
    """El HTML completo que recibe el navegador al abrir cualquier página."""
    return client.get("/login").content.decode()


def test_the_page_declares_its_icons(shell):
    for rel, name in [
        ("icon", "favicon.ico"),
        ("icon", "favicon.svg"),
        ("icon", "favicon-32.png"),
        ("apple-touch-icon", "apple-touch-icon.png"),
    ]:
        assert re.search(rf'<link rel="{rel}" href="[^"]*favicon/{re.escape(name)}"', shell), name


def test_every_icon_the_page_links_exists(shell):
    for name in re.findall(r'href="[^"]*favicon/([^"]+)"', shell):
        assert find(name).is_file()


def test_png_icons_have_the_right_size():
    for name, size in [
        ("favicon-32.png", 32),
        ("apple-touch-icon.png", 180),
        ("icon-192.png", 192),
        ("icon-512.png", 512),
    ]:
        with Image.open(find(name)) as image:
            assert image.size == (size, size), name


def test_the_home_screen_icons_have_no_transparent_corners():
    """iOS pinta de negro lo transparente: el icono va a sangre, con el amarillo hasta el borde."""
    for name in ("apple-touch-icon.png", "icon-192.png", "icon-512.png"):
        with Image.open(find(name)) as image:
            assert image.mode == "RGB", name
            assert image.getpixel((0, 0)) == (255, 230, 0), name


def test_the_ico_has_the_usual_sizes():
    with Image.open(find("favicon.ico")) as image:
        assert {(16, 16), (32, 32), (48, 48)} <= set(image.info["sizes"])


def test_the_manifest_points_to_real_icons(client, db):
    manifest = client.get("/manifest.webmanifest").json()
    assert manifest["name"] == "DocVault" and manifest["display"] == "standalone"
    assert manifest["theme_color"].lower() == "#ffe600"
    assert manifest["icons"]
    for icon in manifest["icons"]:
        assert find(icon["src"].rsplit("/", 1)[-1]).is_file()


def test_favicon_ico_in_the_root_redirects_to_the_static_icon(client, db):
    response = client.get("/favicon.ico")
    assert response.status_code == 302 and response["Location"].endswith("favicon/favicon.ico")
    assert client.post("/favicon.ico").status_code == 405


@pytest.mark.skipif(MASTER is None, reason="no se encuentra la carpeta del frontend")
def test_the_tab_icon_is_the_same_drawing_the_interface_uses():
    """El SVG maestro del frontend (el del logo de la app) y el de la pestaña no pueden desincronizarse."""
    assert MASTER.read_text(encoding="utf-8") == find("favicon.svg").read_text(encoding="utf-8")
