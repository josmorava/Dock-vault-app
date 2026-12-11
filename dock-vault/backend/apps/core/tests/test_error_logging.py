"""Que los fallos queden en el log del servidor: errores 5xx con su ruta y usuario, y errores del navegador."""

import logging
from unittest import mock

import pytest
from django.test import override_settings

from conftest import post_json

pytestmark = pytest.mark.django_db


def test_an_unhandled_error_is_logged_with_user_route_and_traceback(client_for, user, caplog):
    client = client_for(user)
    client.raise_request_exception = False
    with (
        override_settings(DEBUG=False),
        mock.patch("apps.documents.views.render_inertia", side_effect=RuntimeError("boom")),
        caplog.at_level(logging.ERROR),
    ):
        response = client.get("/documents/")
    assert response.status_code == 500
    record = next(r for r in caplog.records if r.name == "django.request")
    text = record.getMessage()
    assert f"user={user.email}" in text and "route=documents/" in text and "status=500" in text
    assert record.exc_info and "boom" in str(record.exc_info[1])


def test_the_log_never_carries_the_real_address_with_its_token(client_for, user, caplog):
    client = client_for(user)
    client.raise_request_exception = False
    with (
        override_settings(DEBUG=False),
        mock.patch("apps.documents.views_share.render_inertia", side_effect=RuntimeError("x")),
        caplog.at_level(logging.ERROR),
    ):
        client.get("/s/abcdefghijklmnopqrstuvwxyz0123456789ABCDEFG")
    text = " ".join(r.getMessage() for r in caplog.records if r.name == "django.request")
    assert "abcdefghijklmnop" not in text and "route=s/<str:token>" in text


def test_the_django_request_logger_writes_to_the_console():
    import django.conf

    config = django.conf.settings.LOGGING["loggers"]
    assert "console" in config["django.request"]["handlers"]
    assert config["django.request"]["level"] == "ERROR"


def test_a_browser_error_is_logged_with_page_message_and_browser(client_for, user, caplog):
    client = client_for(user)
    with caplog.at_level(logging.ERROR):
        response = post_json(
            client,
            "/client-errors",
            {
                "kind": "js",
                "message": "TypeError: x is undefined",
                "where": "app.js:10",
                "page": "/documents/?q=secreto",
            },
            HTTP_USER_AGENT="Mozilla/5.0 (Macintosh; Intel Mac OS X) Chrome/120.0 Safari/537.36",
        )
    assert response.status_code == 204
    text = " ".join(r.getMessage() for r in caplog.records)
    assert "client :: js ::" in text and f"user={user.email}" in text
    assert "TypeError: x is undefined" in text and "page=/documents/" in text
    assert "secreto" not in text and "Chrome" in text


def test_tokens_in_the_page_are_hidden_and_it_works_without_a_session(client_for, caplog):
    with caplog.at_level(logging.ERROR):
        post_json(
            client_for(),
            "/client-errors",
            {"kind": "network", "message": "fallo", "page": "/s/abcdefghijklmnopqrstuvwxyz012345"},
        )
    text = " ".join(r.getMessage() for r in caplog.records)
    assert "abcdefghijklmnop" not in text and "user=anonymous" in text


def test_browser_errors_are_limited_per_address(client_for, caplog, settings):
    client = client_for()
    with caplog.at_level(logging.ERROR):
        for _n in range(25):
            assert post_json(client, "/client-errors", {"message": "x"}).status_code == 204
    assert sum("client ::" in r.getMessage() for r in caplog.records) == 20


def test_junk_bodies_do_not_break_it(client_for):
    client = client_for()
    assert post_json(client, "/client-errors", ["no", "es", "un", "dict"]).status_code == 204
    assert (
        client.post("/client-errors", data="no json", content_type="application/json").status_code
        == 400
    )
