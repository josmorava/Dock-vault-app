"""App instalable (PWA, spec 04): manifiesto, service worker y página sin conexión."""

import pytest

pytestmark = pytest.mark.django_db


def test_the_page_links_the_manifest_and_the_install_meta_tags(client):
    html = client.get("/login").content.decode()
    assert '<link rel="manifest" href="/manifest.webmanifest"' in html
    assert 'name="theme-color"' in html and 'name="apple-mobile-web-app-capable"' in html


def test_manifest_is_installable(client):
    response = client.get("/manifest.webmanifest")
    assert response["Content-Type"] == "application/manifest+json"
    data = response.json()
    assert (
        data["start_url"] == "/documents/"
        and data["scope"] == "/"
        and data["display"] == "standalone"
    )
    sizes = {(i["sizes"], i["purpose"]) for i in data["icons"]}
    assert {("192x192", "any"), ("512x512", "any"), ("512x512", "maskable")} <= sizes


def test_manifest_texts_follow_the_language(client):
    client.cookies["django_language"] = "en"
    data = client.get("/manifest.webmanifest", HTTP_ACCEPT_LANGUAGE="en").json()
    assert data["lang"].startswith("en")
    assert [s["name"] for s in data["shortcuts"]] == ["Documents", "Notes", "Notices"]


def test_service_worker_has_an_offline_fallback_and_caches_no_private_data(client):
    body = client.get("/sw.js").content.decode()
    assert 'addEventListener("fetch"' in body and 'OFFLINE_URL = "/offline"' in body
    assert "/documents" not in body.split("OFFLINE_ASSETS")[1].split("]")[0]


def test_offline_page_is_public_and_has_no_user_data(client, user):
    response = client.get("/offline")
    assert response.status_code == 200
    html = response.content.decode()
    assert "DocVault" in html and user.email not in html
