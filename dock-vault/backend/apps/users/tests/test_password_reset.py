"""Restablecer la contraseña por correo."""

import re

import pytest
from django.conf import settings
from django.core import mail
from django.core.cache import cache
from django.utils import timezone

from apps.users import password_reset
from apps.users.models import Activity
from conftest import post_json

pytestmark = pytest.mark.django_db

NEW = "Nuev4-Contrasena-Segura!"


@pytest.fixture(autouse=True)
def clean_cache():
    cache.clear()
    yield
    cache.clear()


def ask(client, email):
    return post_json(client, "/forgot-password", {"email": email})


def link_from_outbox():
    body = mail.outbox[-1].body
    return re.search(r"https?://[^\s]+/reset-password/[^\s]+", body).group(0)


def path_of(link):
    return "/" + link.split("/", 3)[3]


def test_forgot_page_renders_for_visitors_and_redirects_signed_in_users(
    client_for, user, inertia_headers
):
    data = client_for().get("/forgot-password", **inertia_headers).json()
    assert data["component"] == "Auth/ForgotPassword" and data["props"]["sent"] is False
    sent = client_for().get("/forgot-password?sent=1", **inertia_headers).json()
    assert sent["props"]["sent"] is True
    assert client_for(user).get("/forgot-password")["Location"] == "/documents/"


def test_request_sends_one_email_with_a_working_link(client_for, user):
    response = ask(client_for(), user.email)
    assert response.status_code == 302 and response["Location"] == "/forgot-password?sent=1"
    assert len(mail.outbox) == 1
    message = mail.outbox[0]
    assert message.to == [user.email]
    assert "/reset-password/" in message.body
    assert message.alternatives and "reset-password" in message.alternatives[0][0]
    assert Activity.objects.filter(owner=user, action="password_reset_requested").exists()


def test_email_goes_out_in_the_language_of_the_account(client_for, create_user):
    english = create_user("en@example.com", language="en")
    ask(client_for(), english.email)
    assert mail.outbox[0].subject == "Reset your DocVault password"
    spanish = create_user("es@example.com", language="es")
    ask(client_for(), spanish.email)
    assert mail.outbox[1].subject == "Restablece tu contraseña de DocVault"


def test_unknown_email_gets_the_same_answer_and_sends_nothing(client_for):
    response = ask(client_for(), "nadie@example.com")
    assert response.status_code == 302 and response["Location"] == "/forgot-password?sent=1"
    assert mail.outbox == []


def test_inactive_account_gets_no_email(client_for, user):
    user.is_active = False
    user.save()
    ask(client_for(), user.email)
    assert mail.outbox == []


def test_email_lookup_ignores_case(client_for, user):
    ask(client_for(), user.email.upper())
    assert len(mail.outbox) == 1


def test_invalid_email_shows_the_error_on_the_form(client_for, inertia_headers):
    client = client_for()
    response = ask(client, "no-es-un-correo")
    assert response["Location"] == "/forgot-password"
    page = client.get("/forgot-password", **inertia_headers).json()
    assert page["props"]["errors"]["email"]


def test_requests_are_limited_per_email_and_the_answer_does_not_change(client_for, user, settings):
    settings.PASSWORD_RESET_MAX_PER_EMAIL = 2
    for _ in range(4):
        assert ask(client_for(), user.email)["Location"] == "/forgot-password?sent=1"
    assert len(mail.outbox) == 2


def test_requests_are_limited_per_ip(client_for, create_user, settings):
    settings.PASSWORD_RESET_MAX_PER_IP = 2
    users = [create_user(f"u{i}@example.com") for i in range(4)]
    for u in users:
        ask(client_for(), u.email)
    assert len(mail.outbox) == 2


def test_a_failing_mail_server_does_not_reveal_anything(client_for, user, monkeypatch):
    def boom(*args, **kwargs):
        raise OSError("SMTP caído")

    monkeypatch.setattr(password_reset, "send_reset_email", boom)
    response = ask(client_for(), user.email)
    assert response["Location"] == "/forgot-password?sent=1"


def test_link_page_is_valid_for_a_good_token_and_not_for_a_bad_one(
    client_for, user, inertia_headers
):
    ask(client_for(), user.email)
    good = client_for().get(path_of(link_from_outbox()), **inertia_headers).json()
    assert good["component"] == "Auth/ResetPassword" and good["props"]["valid"] is True
    bad = client_for().get("/reset-password/abc/xyz", **inertia_headers).json()
    assert bad["props"]["valid"] is False


def test_reset_sets_the_new_password_and_the_link_stops_working(client_for, user, test_password):
    ask(client_for(), user.email)
    path = path_of(link_from_outbox())
    response = post_json(
        client_for(), path, {"new_password": NEW, "new_password_confirmation": NEW}
    )
    assert response.status_code == 302 and response["Location"] == "/login?password_updated=1"
    user.refresh_from_db()
    assert user.check_password(NEW) and not user.check_password(test_password)
    assert Activity.objects.filter(owner=user, action="password_reset_done").exists()
    # un solo uso: el mismo enlace ya no vale
    again = post_json(
        client_for(),
        path,
        {"new_password": "Otra-Distinta-9!", "new_password_confirmation": "Otra-Distinta-9!"},
    )
    user.refresh_from_db()
    assert again["Location"] == path and user.check_password(NEW)


def test_reset_closes_every_open_session(client_for, user):
    signed_in = client_for(user)
    assert signed_in.get("/documents/").status_code == 200
    ask(client_for(), user.email)
    post_json(
        client_for(),
        path_of(link_from_outbox()),
        {"new_password": NEW, "new_password_confirmation": NEW},
    )
    assert signed_in.get("/documents/").status_code == 302  # de vuelta al login


def test_reset_lifts_a_lockout_by_failed_attempts(client_for, user, test_password):
    for _ in range(5):
        post_json(client_for(), "/login", {"email": user.email, "password": "mala-contraseña"})
    ask(client_for(), user.email)
    post_json(
        client_for(),
        path_of(link_from_outbox()),
        {"new_password": NEW, "new_password_confirmation": NEW},
    )
    ok = post_json(client_for(), "/login", {"email": user.email, "password": NEW})
    assert ok.status_code == 302 and ok["Location"] == "/documents/"


def test_reset_rejects_weak_or_mismatched_passwords(client_for, user, inertia_headers):
    ask(client_for(), user.email)
    path = path_of(link_from_outbox())
    client = client_for()
    post_json(client, path, {"new_password": "123", "new_password_confirmation": "123"})
    page = client.get(path, **inertia_headers).json()
    assert page["props"]["errors"]["new_password"]
    post_json(client, path, {"new_password": NEW, "new_password_confirmation": NEW + "x"})
    page = client.get(path, **inertia_headers).json()
    assert page["props"]["errors"]["new_password_confirmation"]
    user.refresh_from_db()
    assert not user.check_password(NEW)


def test_link_expires(client_for, user, settings, inertia_headers):
    ask(client_for(), user.email)
    path = path_of(link_from_outbox())
    settings.PASSWORD_RESET_TIMEOUT = -1
    page = client_for().get(path, **inertia_headers).json()
    assert page["props"]["valid"] is False


def test_site_url_is_used_for_the_link_when_set(client_for, user, settings):
    settings.SITE_URL = "https://docvault.example.com"
    ask(client_for(), user.email)
    assert "https://docvault.example.com/reset-password/" in mail.outbox[0].body


def test_activity_entries_are_translatable_texts():
    from apps.users.activity import ACTIONS

    assert ACTIONS["password_reset_requested"] and ACTIONS["password_reset_done"]
    assert timezone.now()  # (la traducción se comprueba en test_translations_complete)


def test_login_shows_a_fixed_notice_after_a_reset(client_for, inertia_headers):
    on = client_for().get("/login?password_updated=1", **inertia_headers).json()
    assert on["props"]["password_updated"] is True
    off = client_for().get("/login", **inertia_headers).json()
    assert off["props"]["password_updated"] is False


def test_email_is_branded_html_with_a_button_and_a_plain_text_fallback(client_for, user):
    ask(client_for(), user.email)
    message = mail.outbox[0]
    html = message.alternatives[0][0]
    link = link_from_outbox()
    assert (
        link in message.body and f'href="{link}"' in html
    )  # el botón y el texto llevan el mismo enlace
    assert "#ffe600" in html and "DocVault" in html  # colores de la marca
    assert "<html" in html and html.count(link) >= 2  # botón + enlace de respaldo


def test_email_greets_by_name_and_embeds_the_app_icon(client_for, user):
    user.name = "Ana"
    user.save(update_fields=["name"])
    ask(client_for(), user.email)
    message = mail.outbox[0]
    html = message.alternatives[0][0]
    assert "Hola, Ana," in message.body and "Hola, Ana," in html
    assert 'src="cid:docvault-logo"' in html
    assert any(
        a.get_content_type() == "image/png" and a["Content-ID"] == "<docvault-logo>"
        for a in message.attachments
    )


def test_email_greeting_without_a_name(client_for, user):
    user.name = ""
    user.save(update_fields=["name"])
    ask(client_for(), user.email)
    assert mail.outbox[0].body.startswith("Hola,\n")


def test_link_lifetime_is_short_and_shown_consistently(client_for, user, inertia_headers):
    assert settings.PASSWORD_RESET_TIMEOUT == 15 * 60
    page = client_for().get("/forgot-password", **inertia_headers).json()
    assert page["props"]["expires_minutes"] == 15
    ask(client_for(), user.email)
    assert "15 minutos" in mail.outbox[0].body


def test_rate_limit_uses_a_cache_shared_between_processes(settings):
    from django.core.cache import cache as default_cache

    assert settings.CACHES["default"]["BACKEND"].endswith("DatabaseCache")
    default_cache.set("probe", 1, 30)
    assert default_cache.get("probe") == 1  # la tabla `django_cache` existe y responde
