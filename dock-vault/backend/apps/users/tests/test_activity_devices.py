"""Historial de actividad, dispositivos conectados y contraseña temporal del admin (spec 04)."""

from datetime import timedelta

import pytest
from django.contrib.sessions.models import Session
from django.core.management import call_command
from django.test import Client
from django.utils import timezone

from apps.core.tests import files as f
from apps.documents.models import Category, Document
from apps.users import activity
from apps.users.devices import describe_device
from apps.users.models import Activity, UserSession
from conftest import post_json

pytestmark = pytest.mark.django_db

CHROME_MAC = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
SAFARI_IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1"


def settings_props(client, headers):
    return client.get("/settings", **headers).json()["props"]


def sign_in(user, password, agent=CHROME_MAC):
    client = Client(HTTP_USER_AGENT=agent)
    post_json(client, "/login", {"email": user.email, "password": password})
    return client


@pytest.mark.parametrize(
    "agent, expected",
    [
        (CHROME_MAC, "Chrome · macOS"),
        (SAFARI_IPHONE, "Safari · iPhone"),
        (
            "Mozilla/5.0 (Windows NT 10.0) AppleWebKit/537.36 Chrome/131 Safari/537.36 Edg/131",
            "Edge · Windows",
        ),
        (
            "Mozilla/5.0 (Android 14; Mobile; rv:133.0) Gecko/133.0 Firefox/133.0",
            "Firefox · Android",
        ),
        ("", ""),
    ],
)
def test_device_names(agent, expected):
    assert describe_device(agent) == expected


def test_login_logout_and_failed_attempts_are_in_the_history(user, test_password, client_for):
    post_json(
        Client(HTTP_USER_AGENT=SAFARI_IPHONE), "/login", {"email": user.email, "password": "mala"}
    )
    client = sign_in(user, test_password)
    client.post("/logout")
    actions = list(
        Activity.objects.filter(owner=user).order_by("id").values_list("action", "device")
    )
    assert actions == [
        ("login_failed", "Safari · iPhone"),
        ("login", "Chrome · macOS"),
        ("logout", "Chrome · macOS"),
    ]


def test_history_shows_translated_labels_and_links_only_to_what_exists(
    auto_login_user, user, inertia_headers
):
    category = Category.objects.get(owner=user, code="identity")
    payload = {
        "file": f.upload("a.png", f.png_bytes()),
        "name": "Cédula",
        "category": str(category.id),
        "note": "",
        "expiration_date": "",
    }
    auto_login_user.post("/documents/", payload)
    doc = Document.objects.get(owner=user)
    entry = settings_props(auto_login_user, inertia_headers)["activity"][0]
    assert (entry["action"], entry["label"], entry["target"]) == (
        "document_uploaded",
        "Subió un documento",
        "Cédula",
    )
    assert entry["url"] == f"/documents/{doc.pk}/"

    auto_login_user.delete(f"/documents/{doc.pk}/")  # a la papelera: el enlace desaparece
    entries = settings_props(auto_login_user, inertia_headers)["activity"]
    assert entries[0]["action"] == "document_trashed" and all(e["url"] is None for e in entries)


def test_history_of_another_account_is_never_shown(auto_login_user, create_user, inertia_headers):
    other = create_user("otra@example.com")
    activity.record(None, "email_changed", user=other)
    actions = [e["action"] for e in settings_props(auto_login_user, inertia_headers)["activity"]]
    assert "email_changed" not in actions


def test_old_activity_is_purged(user):
    activity.record(None, "login", user=user)
    Activity.objects.update(created_at=timezone.now() - timedelta(days=200))
    activity.record(None, "logout", user=user)
    call_command("purge_trash")
    assert list(Activity.objects.values_list("action", flat=True)) == ["logout"]


def test_devices_list_the_current_one_first_and_close_the_others(
    user, test_password, inertia_headers
):
    phone = sign_in(user, test_password, SAFARI_IPHONE)
    laptop = sign_in(user, test_password, CHROME_MAC)
    devices = settings_props(laptop, inertia_headers)["devices"]
    assert [(d["name"], d["current"]) for d in devices] == [
        ("Chrome · macOS", True),
        ("Safari · iPhone", False),
    ]

    assert (
        laptop.post(f"/settings/devices/{devices[0]['id']}/signout").status_code == 404
    )  # el actual no
    laptop.post(f"/settings/devices/{devices[1]['id']}/signout")
    assert phone.get("/settings").status_code == 302  # el iPhone vuelve al login
    assert [d["name"] for d in settings_props(laptop, inertia_headers)["devices"]] == [
        "Chrome · macOS"
    ]


def test_sign_out_all_other_devices(user, test_password, inertia_headers):
    sign_in(user, test_password, SAFARI_IPHONE)
    sign_in(user, test_password, SAFARI_IPHONE)
    laptop = sign_in(user, test_password)
    laptop.post("/settings/devices/signout-others")
    assert UserSession.objects.filter(owner=user).count() == 1
    assert (
        settings_props(laptop, inertia_headers)["flash"]["success"]
        == "2 dispositivos desconectados."
    )


def test_changing_the_password_drops_the_other_devices_from_the_list(
    user, test_password, inertia_headers
):
    sign_in(user, test_password, SAFARI_IPHONE)
    laptop = sign_in(user, test_password)
    new = "OtraClave-muy-larga-2026"
    post_json(
        laptop,
        "/settings/password",
        {"current_password": test_password, "new_password": new, "new_password_confirmation": new},
        method="put",
    )
    devices = settings_props(laptop, inertia_headers)["devices"]
    assert [d["current"] for d in devices] == [True]


def test_someone_elses_device_cannot_be_closed(auto_login_user, create_user, test_password):
    other = create_user("otra@example.com")
    sign_in(other, test_password)
    row = UserSession.objects.get(owner=other)
    assert auto_login_user.post(f"/settings/devices/{row.pk}/signout").status_code == 404
    assert Session.objects.filter(session_key=row.session_key).exists()


# --- contraseña temporal (admin) ---------------------------------------------------------------


@pytest.fixture
def admin_client(admin_user, client_for):
    return client_for(admin_user)


def reset(client, target, password="Temporal-2026-segura"):
    return post_json(client, f"/settings/users/{target.pk}/password", {"password": password})


def test_admin_sets_a_temporary_password_and_closes_its_sessions(
    admin_client, user, test_password, settings
):
    settings.ALLOW_ADMIN_PASSWORD_RESET = True
    phone = sign_in(user, test_password, SAFARI_IPHONE)
    assert reset(admin_client, user).status_code in (302, 303)
    user.refresh_from_db()
    assert user.check_password("Temporal-2026-segura")
    assert phone.get("/settings").status_code == 302
    assert Activity.objects.filter(owner=user, action="password_reset_by_admin").exists()


def test_temporary_password_is_validated(admin_client, user, settings, inertia_headers):
    settings.ALLOW_ADMIN_PASSWORD_RESET = True
    reset(admin_client, user, password="123")
    errors = settings_props(admin_client, inertia_headers)["errors"]
    assert f"reset_{user.pk}.password" in errors


def test_only_admins_and_only_when_enabled(
    admin_client, auto_login_user, user, admin_user, settings
):
    settings.ALLOW_ADMIN_PASSWORD_RESET = True
    assert reset(auto_login_user, admin_user).status_code == 404  # una persona normal no puede
    settings.ALLOW_ADMIN_PASSWORD_RESET = False  # producción
    assert reset(admin_client, user).status_code == 404
    user.refresh_from_db()
    assert not user.check_password("Temporal-2026-segura")


def test_settings_say_whether_the_reset_is_available(admin_client, settings, inertia_headers):
    settings.ALLOW_ADMIN_PASSWORD_RESET = False
    assert settings_props(admin_client, inertia_headers)["admin_password_reset"] is False
