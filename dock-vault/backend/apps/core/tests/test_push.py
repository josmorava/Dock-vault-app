"""Notificaciones push: suscripción, service worker y `send_reminders` (paso 3.8). `webpush` va simulado."""

import json
from datetime import timedelta
from io import StringIO
from types import SimpleNamespace

import pytest
from django.core.management import call_command
from django.utils import timezone
from pywebpush import WebPushException

from apps.core import dates, push
from apps.core.tests.test_reminders import doc, in_days, note
from apps.users.models import PushSubscription
from conftest import post_json

pytestmark = pytest.mark.django_db

SUB = {"endpoint": "https://push.example.com/abc", "keys": {"p256dh": "p-key", "auth": "a-key"}}


@pytest.fixture(autouse=True)
def vapid(settings):
    settings.VAPID_PUBLIC_KEY = "public-test-key"
    settings.VAPID_PRIVATE_KEY = "private-test-key"


@pytest.fixture
def sent(monkeypatch):
    """Lo que se habría enviado: (endpoint, payload)."""
    calls = []

    def fake(subscription_info, data, **kwargs):
        calls.append((subscription_info["endpoint"], json.loads(data)))

    monkeypatch.setattr(push, "webpush", fake)
    return calls


def device(owner, endpoint=SUB["endpoint"]):
    return PushSubscription.objects.create(owner=owner, endpoint=endpoint, p256dh="p", auth="a")


# --- envío ---------------------------------------------------------------------------------------


def test_a_reminder_that_arrived_is_pushed_once_in_the_owners_language(user, sent):
    device(user)
    item = note(user, "Llamar al banco", remind_at=timezone.now() - timedelta(minutes=1))
    assert push.send_due_notices() == 1
    assert sent == [
        (
            SUB["endpoint"],
            {"title": "Recordatorio", "body": "Llamar al banco", "url": f"/notes/?open={item.pk}"},
        )
    ]
    item.refresh_from_db()
    assert item.reminder_sent_at is not None
    assert push.send_due_notices() == 0 and len(sent) == 1  # no se repite


def test_future_reminders_and_far_dates_are_not_pushed(user, sent):
    device(user)
    note(user, "Futuro", remind_at=timezone.now() + timedelta(hours=1))
    note(user, "Lejana", due_date=in_days(31))
    doc(user, "Cédula", 31)
    assert push.send_due_notices() == 0 and sent == []


def test_a_reminder_already_seen_in_the_app_is_marked_but_not_pushed(user, sent):
    device(user)
    now = timezone.now()
    item = note(user, "Visto", remind_at=now - timedelta(hours=1), reminder_seen_at=now)
    push.send_due_notices()
    item.refresh_from_db()
    assert sent == [] and item.reminder_sent_at is not None


def test_notes_and_documents_entering_expiring_soon_are_pushed(user, sent):
    device(user)
    soon = note(user, "Renovar seguro", due_date=in_days(5))
    late = note(user, "Pagar luz", due_date=in_days(-1))
    passport = doc(user, "Pasaporte", 30)
    assert push.send_due_notices() == 3
    by_body = {payload["body"]: payload for _endpoint, payload in sent}
    assert by_body["Renovar seguro"]["title"] == "Por vencer"
    assert by_body["Pagar luz"]["title"] == "Vencido"
    assert by_body["Pasaporte"]["url"] == f"/documents/{passport.pk}/"
    for item in (soon, late):
        item.refresh_from_db()
        assert item.due_notified_at is not None
    passport.refresh_from_db()
    assert passport.expiry_notified_at is not None


def test_english_users_get_english_notices(create_user, sent):
    owner = create_user("en@example.com", language="en-us")
    device(owner)
    note(owner, "Call the bank", remind_at=timezone.now() - timedelta(minutes=1))
    push.send_due_notices()
    assert sent[0][1]["title"] == "Reminder"


def test_every_device_of_the_owner_gets_it_and_nobody_else(user, create_user, sent):
    device(user)
    device(user, "https://push.example.com/phone")
    device(create_user("otro@example.com"), "https://push.example.com/stranger")
    note(user, "Nota", remind_at=timezone.now() - timedelta(minutes=1))
    push.send_due_notices()
    assert sorted(endpoint for endpoint, _ in sent) == [
        "https://push.example.com/abc",
        "https://push.example.com/phone",
    ]


def test_without_devices_the_notice_is_still_marked(user, sent):
    item = note(user, "Nota", remind_at=timezone.now() - timedelta(minutes=1))
    assert push.send_due_notices() == 1
    item.refresh_from_db()
    assert item.reminder_sent_at is not None


def test_without_vapid_keys_nothing_is_sent_or_marked(settings, user, sent):
    settings.VAPID_PRIVATE_KEY = ""
    device(user)
    item = note(user, "Nota", remind_at=timezone.now() - timedelta(minutes=1))
    assert push.send_due_notices() == 0
    item.refresh_from_db()
    assert sent == [] and item.reminder_sent_at is None


@pytest.mark.parametrize("status, kept", [(410, False), (404, False), (500, True)])
def test_gone_subscriptions_are_deleted_and_other_errors_keep_them(monkeypatch, user, status, kept):
    def failing(**kwargs):
        raise WebPushException("push failed", response=SimpleNamespace(status_code=status))

    monkeypatch.setattr(push, "webpush", failing)
    device(user)
    assert push.send(user, {"title": "t", "body": "b", "url": "/"}) == 0
    assert PushSubscription.objects.filter(owner=user).exists() is kept


def test_command_runs_the_sender(user, sent):
    device(user)
    note(user, "Nota", remind_at=timezone.now() - timedelta(minutes=1))
    out = StringIO()
    call_command("send_reminders", stdout=out)
    assert "1" in out.getvalue() and len(sent) == 1


def test_changing_the_due_date_rearms_the_push(auto_login_user, user, sent):
    item = note(user, "Seguro", due_date=in_days(5))
    push.send_due_notices()
    post_json(
        auto_login_user,
        f"/notes/{item.pk}/",
        {
            "title": "Seguro",
            "content": "",
            "due_date": (dates.today() + timedelta(days=6)).isoformat(),
        },
        method="put",
    )
    item.refresh_from_db()
    assert item.due_notified_at is None
    assert push.send_due_notices() == 1


# --- suscripción ----------------------------------------------------------------------------------


def test_subscribe_saves_this_device(auto_login_user, user):
    response = post_json(auto_login_user, "/notifications/subscribe", SUB)
    assert response.status_code == 302 and response["Location"] == "/settings"
    sub = PushSubscription.objects.get(owner=user)
    assert (sub.endpoint, sub.p256dh, sub.auth) == (SUB["endpoint"], "p-key", "a-key")
    post_json(auto_login_user, "/notifications/subscribe", SUB)  # repetir no duplica
    assert PushSubscription.objects.count() == 1


def test_an_endpoint_used_by_another_account_moves_to_the_new_one(
    auto_login_user, user, create_user
):
    device(create_user("antes@example.com"))
    post_json(auto_login_user, "/notifications/subscribe", SUB)
    assert PushSubscription.objects.get(endpoint=SUB["endpoint"]).owner == user


@pytest.mark.parametrize(
    "body",
    [
        {**SUB, "endpoint": "http://push.example.com/abc"},
        {**SUB, "keys": {"p256dh": "", "auth": "a"}},
        {},
    ],
)
def test_subscribe_rejects_invalid_data(auto_login_user, inertia_headers, body):
    post_json(auto_login_user, "/notifications/subscribe", body)
    assert not PushSubscription.objects.exists()
    flash = auto_login_user.get("/settings", **inertia_headers).json()["props"]["flash"]
    assert flash["error"]


def test_unsubscribe_only_touches_my_own_device(auto_login_user, user, create_user):
    mine = device(user)
    theirs = device(create_user("otro@example.com"), "https://push.example.com/theirs")
    post_json(auto_login_user, "/notifications/unsubscribe", {"endpoint": theirs.endpoint})
    post_json(auto_login_user, "/notifications/unsubscribe", {"endpoint": mine.endpoint})
    assert list(PushSubscription.objects.all()) == [theirs]


def test_test_notification(auto_login_user, user, inertia_headers, sent):
    auto_login_user.post("/notifications/test")
    props = auto_login_user.get("/settings", **inertia_headers).json()["props"]
    assert props["flash"]["error"] and sent == []
    device(user)
    auto_login_user.post("/notifications/test")
    props = auto_login_user.get("/settings", **inertia_headers).json()["props"]
    assert props["flash"]["success"] and sent[0][1]["url"] == "/reminders/"


def test_settings_share_the_public_key_and_device_count(
    auto_login_user, user, settings, inertia_headers
):
    device(user)
    props = auto_login_user.get("/settings", **inertia_headers).json()["props"]
    assert props["push"] == {"public_key": "public-test-key", "devices": 1}
    settings.VAPID_PRIVATE_KEY = ""
    props = auto_login_user.get("/settings", **inertia_headers).json()["props"]
    assert props["push"]["public_key"] == ""  # sin claves no se ofrece la opción


def test_push_routes_need_login_and_post(client_for, auto_login_user):
    assert client_for().post("/notifications/test").status_code == 302
    assert auto_login_user.get("/notifications/subscribe").status_code == 405


def test_service_worker_is_served_from_the_root(client_for):
    response = client_for().get("/sw.js")
    assert response.status_code == 200
    assert response["Content-Type"].startswith("application/javascript")
    assert response["Service-Worker-Allowed"] == "/"
    assert response["Cache-Control"] == "no-cache"
    body = response.content.decode()
    assert "notificationclick" in body and "{%" not in body
