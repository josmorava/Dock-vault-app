import time

import pytest

from apps.users import two_factor
from apps.users.models import Activity, RecoveryCode
from conftest import post_json

pytestmark = pytest.mark.django_db

RFC_SECRET = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"  # «12345678901234567890» en base32 (RFC 6238)


def props_of(client, url, inertia_headers):
    return client.get(url, **inertia_headers).json()["props"]


def now_code(secret):
    return two_factor.code_at(secret, int(time.time() // two_factor.PERIOD))


@pytest.fixture
def secured(create_user):
    """Una cuenta con la verificación en dos pasos ya activa; devuelve (usuario, secreto, códigos de respaldo)."""
    user = create_user("dos@example.com")
    secret = two_factor.new_secret()
    step = int(time.time() // two_factor.PERIOD) - 5
    codes = two_factor.enable(user, secret, step)
    return user, secret, codes


def test_codes_match_the_rfc_test_vectors():
    # RFC 6238, tiempo 59 s → 94287082 (8 dígitos); con 6 dígitos son los últimos seis
    assert two_factor.code_at(RFC_SECRET, 59 // 30) == "287082"
    assert two_factor.code_at(RFC_SECRET, 1111111109 // 30) == "081804"


def test_a_code_is_accepted_with_one_interval_of_drift_but_not_more():
    secret = two_factor.new_secret()
    now = 1_700_000_000
    step = now // 30
    assert two_factor.matching_step(secret, two_factor.code_at(secret, step), now) == step
    assert two_factor.matching_step(secret, two_factor.code_at(secret, step - 1), now) == step - 1
    assert two_factor.matching_step(secret, two_factor.code_at(secret, step + 3), now) is None
    assert two_factor.matching_step(secret, "12345", now) is None
    assert two_factor.matching_step(secret, "abcdef", now) is None


def test_the_secret_is_stored_encrypted(secured):
    user, secret, _codes = secured
    user.refresh_from_db()
    assert secret not in user.totp_secret
    assert two_factor.unseal(user.totp_secret) == secret


def test_recovery_codes_are_stored_hashed_and_work_once(secured):
    user, _secret, codes = secured
    assert len(codes) == 8 and RecoveryCode.objects.filter(owner=user).count() == 8
    assert not RecoveryCode.objects.filter(digest__in=[c.replace("-", "") for c in codes]).exists()
    assert two_factor.use_recovery_code(user, codes[0].upper())  # mayúsculas y guion no importan
    assert not two_factor.use_recovery_code(user, codes[0])
    assert two_factor.recovery_left(user) == 7


def test_setup_shows_qr_and_enabling_needs_a_valid_code(
    client_for, user, test_password, inertia_headers
):
    client = client_for(user)
    client.post("/settings/two-factor/start")
    setup = props_of(client, "/settings", inertia_headers)["two_factor"]["setup"]
    assert setup["qr"].startswith("data:image/svg+xml") and setup["secret"]
    secret = setup["secret"].replace(" ", "")

    post_json(client, "/settings/two-factor/enable", {"code": "000000"})
    user.refresh_from_db()
    assert not user.totp_enabled

    post_json(client, "/settings/two-factor/enable", {"code": now_code(secret)})
    user.refresh_from_db()
    assert user.totp_enabled and user.totp_enabled_at
    shown = props_of(client, "/settings", inertia_headers)["two_factor"]
    assert shown["enabled"] and shown["recovery_left"] == 8
    assert len(shown["new_codes"] or []) == 8 or shown["new_codes"] is None
    again = props_of(client, "/settings", inertia_headers)["two_factor"]
    assert again["new_codes"] is None  # los códigos se enseñan una sola vez
    assert Activity.objects.filter(owner=user, action="two_factor_enabled").exists()


def test_new_codes_are_shown_once_and_survive_a_partial_reload(client_for, user, inertia_headers):
    client = client_for(user)
    client.post("/settings/two-factor/start")
    secret = props_of(client, "/settings", inertia_headers)["two_factor"]["setup"][
        "secret"
    ].replace(" ", "")
    post_json(client, "/settings/two-factor/enable", {"code": now_code(secret)})
    partial = {
        **inertia_headers,
        "HTTP_X_INERTIA_PARTIAL_DATA": "devices",
        "HTTP_X_INERTIA_PARTIAL_COMPONENT": "Settings/Index",
    }
    props_of(client, "/settings", partial)
    full = props_of(client, "/settings", inertia_headers)["two_factor"]
    assert len(full["new_codes"]) == 8


def test_login_with_two_factor_asks_for_the_code_before_opening_the_session(
    client_for, secured, test_password
):
    user, secret, _codes = secured
    client = client_for()
    response = post_json(client, "/login", {"email": user.email, "password": test_password})
    assert response.status_code == 302 and response["Location"] == "/login/two-factor"
    assert "_auth_user_id" not in client.session

    response = post_json(client, "/login/two-factor", {"code": now_code(secret)})
    assert response.status_code == 302 and response["Location"] == "/documents/"
    assert client.session["_auth_user_id"] == str(user.pk)
    assert client.get("/documents/").status_code == 200


def test_a_wrong_code_does_not_log_in_and_five_cancel_the_attempt(
    client_for, secured, test_password
):
    user, _secret, _codes = secured
    client = client_for()
    post_json(client, "/login", {"email": user.email, "password": test_password})
    for _n in range(4):
        response = post_json(client, "/login/two-factor", {"code": "000000"})
        assert response["Location"] == "/login/two-factor"
    response = post_json(client, "/login/two-factor", {"code": "000000"})
    assert response["Location"] == "/login"
    assert "_auth_user_id" not in client.session
    assert Activity.objects.filter(owner=user, action="two_factor_failed").count() == 5
    # sin intento pendiente, la página del código devuelve al inicio de sesión
    assert client.get("/login/two-factor")["Location"] == "/login"


def test_a_code_cannot_be_used_twice(client_for, secured, test_password):
    user, secret, _codes = secured
    code = now_code(secret)
    first = client_for()
    post_json(first, "/login", {"email": user.email, "password": test_password})
    assert post_json(first, "/login/two-factor", {"code": code})["Location"] == "/documents/"
    second = client_for()
    post_json(second, "/login", {"email": user.email, "password": test_password})
    assert post_json(second, "/login/two-factor", {"code": code})["Location"] == "/login/two-factor"


def test_a_recovery_code_logs_in_once(client_for, secured, test_password):
    user, _secret, codes = secured
    client = client_for()
    post_json(client, "/login", {"email": user.email, "password": test_password})
    response = post_json(client, "/login/two-factor", {"code": codes[0]})
    assert response["Location"] == "/documents/"
    assert Activity.objects.filter(owner=user, action="recovery_code_used").exists()
    other = client_for()
    post_json(other, "/login", {"email": user.email, "password": test_password})
    assert (
        post_json(other, "/login/two-factor", {"code": codes[0]})["Location"] == "/login/two-factor"
    )


def test_trusting_the_browser_skips_the_code_next_time(client_for, secured, test_password):
    user, secret, _codes = secured
    client = client_for()
    post_json(client, "/login", {"email": user.email, "password": test_password})
    response = post_json(client, "/login/two-factor", {"code": now_code(secret), "remember": True})
    assert "dv_2fa" in response.cookies
    client.post("/logout")
    again = post_json(client, "/login", {"email": user.email, "password": test_password})
    assert again["Location"] == "/documents/"


def test_the_trusted_browser_stops_working_when_two_factor_is_reset(
    client_for, secured, test_password
):
    user, secret, _codes = secured
    client = client_for()
    post_json(client, "/login", {"email": user.email, "password": test_password})
    post_json(client, "/login/two-factor", {"code": now_code(secret), "remember": True})
    client.post("/logout")
    two_factor.disable(user)
    two_factor.enable(user, two_factor.new_secret(), 0)
    again = post_json(client, "/login", {"email": user.email, "password": test_password})
    assert again["Location"] == "/login/two-factor"


def test_the_pending_login_expires(client_for, secured, test_password, settings):
    user, secret, _codes = secured
    settings.TWO_FACTOR_PENDING_SECONDS = -1
    client = client_for()
    post_json(client, "/login", {"email": user.email, "password": test_password})
    assert client.get("/login/two-factor")["Location"] == "/login"


def test_turning_it_off_needs_password_and_code(client_for, secured, test_password):
    user, secret, _codes = secured
    client = client_for(user)
    post_json(client, "/settings/two-factor/disable", {"password": "bad", "code": now_code(secret)})
    user.refresh_from_db()
    assert user.totp_enabled
    post_json(client, "/settings/two-factor/disable", {"password": test_password, "code": "000000"})
    user.refresh_from_db()
    assert user.totp_enabled
    post_json(
        client,
        "/settings/two-factor/disable",
        {"password": test_password, "code": now_code(secret)},
    )
    user.refresh_from_db()
    assert not user.totp_enabled and not user.totp_secret
    assert not RecoveryCode.objects.filter(owner=user).exists()
    assert Activity.objects.filter(owner=user, action="two_factor_disabled").exists()


def test_renewing_recovery_codes_replaces_the_old_ones(client_for, secured, test_password):
    user, _secret, old = secured
    client = client_for(user)
    post_json(client, "/settings/two-factor/recovery", {"password": "bad"})
    assert two_factor.use_recovery_code(user, old[1])  # sigue valiendo: no se renovó
    post_json(client, "/settings/two-factor/recovery", {"password": test_password})
    assert not two_factor.use_recovery_code(user, old[2])
    assert two_factor.recovery_left(user) == 8


def test_an_admin_can_turn_it_off_for_a_locked_out_account(client_for, admin_user, secured):
    user, _secret, _codes = secured
    client = client_for(admin_user)
    client.post(f"/admin-panel/users/{user.pk}/two-factor")
    user.refresh_from_db()
    assert not user.totp_enabled
    assert Activity.objects.filter(owner=admin_user, action="user_two_factor_reset").exists()


def test_a_regular_user_cannot_reset_someone_elses(client_for, user, secured):
    other, _secret, _codes = secured
    client_for(user).post(f"/admin-panel/users/{other.pk}/two-factor")
    other.refresh_from_db()
    assert other.totp_enabled


def test_the_admin_list_flags_accounts_with_two_factor(
    client_for, admin_user, secured, inertia_headers
):
    props = client_for(admin_user).get("/admin-panel/", **inertia_headers).json()["props"]
    rows = {row["email"]: row for row in props["accounts"]}
    assert rows["dos@example.com"]["two_factor"] is True
    assert rows[admin_user.email]["two_factor"] is False
