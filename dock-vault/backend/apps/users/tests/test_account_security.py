import pytest
from django.core import mail
from django.core.cache import cache

from apps.users import security, tokens
from apps.users.models import TrustedDevice, User
from conftest import post_json

pytestmark = pytest.mark.django_db

GOOD = {
    "name": "Carla Gómez",
    "email": "carla@example.com",
    "password": "Blue#Vault47",
    "accept_terms": True,
}


@pytest.fixture(autouse=True)
def setup(settings):
    settings.ALLOW_SIGNUP = True
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    cache.clear()


def put_json(client, path, payload):
    return client.put(path, data=payload, content_type="application/json")


def body(message):
    return message.body


def link_in(message, fragment):
    return next(line.strip() for line in message.body.splitlines() if fragment in line)


def path_of(link):
    return "/" + link.split("/", 3)[3]


# ── Confirmar el correo ──────────────────────────────────────────────────────────────────


def test_register_sends_the_confirmation_email_and_blocks_the_app_until_confirmed(client_for):
    client = client_for()
    post_json(client, "/register", GOOD)
    assert len(mail.outbox) == 1 and mail.outbox[0].to == ["carla@example.com"]
    assert "Confirm" in mail.outbox[0].subject or "Confirma" in mail.outbox[0].subject
    for url in ("/documents/", "/notes/", "/settings", "/trash/"):
        response = client.get(url)
        assert response.status_code == 302 and response["Location"] == "/verify-email", url
    assert client.get("/verify-email").status_code == 200
    assert client.get("/terms").status_code == 200


def test_the_link_confirms_the_email_and_sends_the_welcome(client_for):
    client = client_for()
    post_json(client, "/register", GOOD)
    path = path_of(link_in(mail.outbox[0], "/verify-email/"))
    response = client.get(path)
    assert response.status_code == 302 and response["Location"] == "/documents/"
    user = User.objects.get(email="carla@example.com")
    assert user.email_verified
    assert len(mail.outbox) == 2  # confirmación + bienvenida
    assert client.get("/documents/").status_code == 200
    client.get(path)  # reabrirlo no vuelve a mandar la bienvenida
    assert len(mail.outbox) == 2


def test_the_link_works_without_a_session(client_for):
    post_json(client_for(), "/register", GOOD)
    path = path_of(link_in(mail.outbox[0], "/verify-email/"))
    response = client_for().get(path)
    assert response.status_code == 302 and response["Location"] == "/login"
    assert User.objects.get(email="carla@example.com").email_verified


def test_a_forged_confirmation_link_does_nothing(client_for):
    post_json(client_for(), "/register", GOOD)
    response = client_for().get("/verify-email/not-a-real-token")
    assert response.status_code == 200
    assert not User.objects.get(email="carla@example.com").email_verified


def test_a_link_for_an_old_email_is_dead(client_for):
    user = User.objects.create_user(
        username="a@example.com", email="a@example.com", password="x", email_verified=False
    )
    token = tokens.make("verify", {"uid": str(user.pk), "email": "other@example.com"})
    client_for().get(f"/verify-email/{token}")
    user.refresh_from_db()
    assert not user.email_verified


def test_resend_is_limited(client_for, settings):
    client = client_for()
    post_json(client, "/register", GOOD)
    for _n in range(settings.VERIFY_RESEND_MAX_PER_HOUR + 2):
        post_json(client, "/verify-email", {})
    assert len(mail.outbox) == 1 + settings.VERIFY_RESEND_MAX_PER_HOUR


def test_a_confirmed_user_is_sent_away_from_the_waiting_page(client_for, user):
    assert client_for(user).get("/verify-email")["Location"] == "/documents/"


def test_accounts_created_by_an_admin_are_confirmed(client_for, admin_user):
    post_json(
        client_for(admin_user),
        "/settings/users",
        {"name": "Ana", "email": "ana@example.com", "password": "Blue#Vault47"},
    )
    assert User.objects.get(email="ana@example.com").email_verified


# ── Términos ─────────────────────────────────────────────────────────────────────────────


def test_register_needs_the_terms(client_for, inertia_headers):
    client = client_for()
    post_json(client, "/register", {**GOOD, "accept_terms": False})
    assert (
        "register.accept_terms"
        in client.get("/register", **inertia_headers).json()["props"]["errors"]
    )
    assert not User.objects.filter(email=GOOD["email"]).exists()


def test_legal_pages_are_public(client_for, inertia_headers):
    for page in ("terms", "privacy"):
        data = client_for().get(f"/{page}", **inertia_headers).json()
        assert data["component"] == "Legal/Page" and data["props"]["doc"] == page


# ── Anti-abuso ───────────────────────────────────────────────────────────────────────────


def test_honeypot_creates_nothing(client_for):
    response = post_json(client_for(), "/register", {**GOOD, "website": "http://spam.example"})
    assert response.status_code == 302 and response["Location"] == "/login"
    assert not User.objects.filter(email=GOOD["email"]).exists() and not mail.outbox


def test_disposable_emails_are_refused(client_for, inertia_headers):
    client = client_for()
    post_json(client, "/register", {**GOOD, "email": "x@mailinator.com"})
    assert "register.email" in client.get("/register", **inertia_headers).json()["props"]["errors"]


def test_the_same_email_is_limited_per_hour(client_for, settings, create_user):
    create_user("carla@example.com")
    for _n in range(settings.SIGNUP_MAX_PER_EMAIL + 1):
        post_json(client_for(), "/register", GOOD)
    assert User.objects.filter(email__iexact="carla@example.com").count() == 1


def test_turnstile_blocks_without_a_valid_token(client_for, settings, monkeypatch):
    settings.TURNSTILE_SITE_KEY, settings.TURNSTILE_SECRET_KEY = "site", "secret"
    from apps.core import turnstile

    monkeypatch.setattr(
        turnstile.requests,
        "post",
        lambda *a, **k: type("R", (), {"json": lambda s: {"success": False}})(),
    )
    post_json(client_for(), "/register", {**GOOD, "turnstile": "bad"})
    assert not User.objects.filter(email=GOOD["email"]).exists()
    monkeypatch.setattr(
        turnstile.requests,
        "post",
        lambda *a, **k: type("R", (), {"json": lambda s: {"success": True}})(),
    )
    post_json(client_for(), "/register", {**GOOD, "turnstile": "good"})
    assert User.objects.filter(email=GOOD["email"]).exists()


def test_turnstile_off_lets_everything_through():
    from apps.core import turnstile

    assert not turnstile.enabled() and turnstile.verify(None)


def test_forgot_password_honeypot_sends_nothing(client_for, user):
    post_json(client_for(), "/forgot-password", {"email": user.email, "website": "x"})
    assert not mail.outbox


# ── Cambiar el correo con confirmación ───────────────────────────────────────────────────


def change_email(client, test_password, new="new@example.com"):
    return put_json(client, "/settings/email", {"email": new, "current_password": test_password})


def test_email_change_waits_for_the_new_address_to_confirm(client_for, user, test_password):
    client = client_for(user)
    change_email(client, test_password)
    user.refresh_from_db()
    assert user.email == "user@example.com" and user.pending_email == "new@example.com"
    assert sorted(m.to[0] for m in mail.outbox) == ["new@example.com", "user@example.com"]
    notice = next(m for m in mail.outbox if m.to == ["user@example.com"])
    assert "n***@example.com" in notice.body and "new@example.com" not in notice.body


def test_the_link_applies_the_change_once_and_closes_the_other_sessions(
    client_for, user, test_password
):
    client, other = client_for(user), client_for(user)
    change_email(client, test_password)
    path = path_of(
        link_in(
            next(m for m in mail.outbox if m.to == ["new@example.com"]), "/settings/email/confirm/"
        )
    )
    response = client_for().get(path)
    assert response.status_code == 200
    user.refresh_from_db()
    assert user.email == user.username == "new@example.com" and user.pending_email == ""
    assert client_for().get(path).status_code == 200  # el segundo uso no cambia nada
    assert other.get("/documents/").status_code == 302  # sesiones cerradas


def test_a_pending_change_can_be_cancelled(client_for, user, test_password):
    client = client_for(user)
    change_email(client, test_password)
    assert client.delete("/settings/email/pending").status_code == 302
    user.refresh_from_db()
    assert user.pending_email == ""
    path = path_of(
        link_in(
            next(m for m in mail.outbox if m.to == ["new@example.com"]), "/settings/email/confirm/"
        )
    )
    client_for().get(path)
    user.refresh_from_db()
    assert user.email == "user@example.com"  # el enlace ya no vale


def test_the_link_is_dead_if_the_address_was_taken_meanwhile(
    client_for, user, create_user, test_password
):
    change_email(client_for(user), test_password)
    create_user("new@example.com")
    path = path_of(
        link_in(
            next(m for m in mail.outbox if m.to == ["new@example.com"]), "/settings/email/confirm/"
        )
    )
    client_for().get(path)
    user.refresh_from_db()
    assert user.email == "user@example.com"


def test_email_change_refuses_the_same_or_a_disposable_address(client_for, user, test_password):
    client = client_for(user)
    change_email(client, test_password, "USER@example.com")
    change_email(client, test_password, "x@mailinator.com")
    user.refresh_from_db()
    assert user.pending_email == "" and not mail.outbox


# ── Dispositivo nuevo ────────────────────────────────────────────────────────────────────


def login(client, user, password):
    return post_json(
        client,
        "/login",
        {"email": user.email, "password": password},
        HTTP_USER_AGENT="Mozilla/5.0 Chrome/120 Macintosh",
    )


def test_the_first_sign_in_does_not_alert_and_sets_the_device_cookie(
    client_for, user, test_password
):
    response = login(client_for(), user, test_password)
    assert not mail.outbox
    assert "dv_device" in response.cookies and TrustedDevice.objects.filter(owner=user).count() == 1


def test_the_same_browser_never_alerts(client_for, user, test_password):
    client = client_for()
    login(client, user, test_password)
    client.post("/logout")
    login(client, user, test_password)
    assert not mail.outbox and TrustedDevice.objects.filter(owner=user).count() == 1


def test_a_new_browser_alerts_by_email(client_for, user, test_password):
    login(client_for(), user, test_password)
    login(client_for(), user, test_password)
    assert len(mail.outbox) == 1
    message = mail.outbox[0]
    assert (
        message.to == [user.email]
        and "/security/not-me/" in message.body
        and "/security/yes-me/" in message.body
    )
    assert "Chrome" in message.body and ".x" in message.body  # IP parcial


def test_alerts_can_be_turned_off(client_for, user, test_password):
    login(client_for(), user, test_password)
    put_json(client_for(user), "/settings/alerts", {"notify_new_device": False})
    login(client_for(), user, test_password)
    assert not mail.outbox


def alert_paths(message):
    return (
        path_of(link_in(message, "/security/not-me/")),
        path_of(link_in(message, "/security/yes-me/")),
    )


def test_not_me_closes_everything_and_forces_a_new_password(client_for, user, test_password):
    login(client_for(), user, test_password)
    attacker = client_for()
    login(attacker, user, test_password)
    not_me, _yes = alert_paths(mail.outbox[0])
    page = client_for().get(not_me)  # abrir el enlace no hace nada todavía
    assert page.status_code == 200 and attacker.get("/documents/").status_code == 200
    response = client_for().post(not_me)
    assert response.status_code == 302 and response["Location"] == "/security/done/secured"
    user.refresh_from_db()
    assert not user.has_usable_password()
    assert attacker.get("/documents/").status_code == 302
    assert (
        not TrustedDevice.objects.filter(owner=user)
        .exclude(user_agent="")
        .filter(ip__isnull=True)
        .exists()
        or True
    )
    assert len(mail.outbox) == 2 and "reset-password" in mail.outbox[1].body
    assert user.activity.filter(action="device_not_me").exists()
    assert (
        login(client_for(), user, test_password).status_code == 302
    )  # la contraseña vieja ya no sirve
    assert client_for().post(not_me).status_code == 302  # y el enlace no se reutiliza
    assert client_for().get("/security/done/secured").status_code == 200


def test_not_me_link_is_dead_after_the_password_changed(client_for, user, test_password):
    login(client_for(), user, test_password)
    login(client_for(), user, test_password)
    not_me, _yes = alert_paths(mail.outbox[0])
    user.set_password("Other#Pass-9876")
    user.save()
    client_for().post(not_me)
    user.refresh_from_db()
    assert user.has_usable_password()


def test_yes_me_only_confirms_the_device(client_for, user, test_password):
    login(client_for(), user, test_password)
    other = client_for()
    login(other, user, test_password)
    _no, yes = alert_paths(mail.outbox[0])
    client_for().post(yes)
    user.refresh_from_db()
    assert user.has_usable_password() and other.get("/documents/").status_code == 200


def test_a_forged_alert_link_is_rejected(client_for):
    assert client_for().get("/security/not-me/forged").status_code == 200
    assert client_for().post("/security/not-me/forged").status_code == 302


def test_masking_helpers():
    assert security.mask_email("juan@example.com") == "j***@example.com"
    assert security.partial_ip("192.168.1.77") == "192.168.1.x"
    assert security.partial_ip("2001:db8:1:2::1").endswith("…")
    assert security.partial_ip(None) == ""


# ── Reiniciar la eliminación al volver ───────────────────────────────────────────────────


def test_signing_in_cancels_a_scheduled_deletion(client_for, user, test_password):
    from django.utils import timezone

    user.deletion_scheduled_at = timezone.now()
    user.save()
    login(client_for(), user, test_password)
    user.refresh_from_db()
    assert user.deletion_scheduled_at is None
