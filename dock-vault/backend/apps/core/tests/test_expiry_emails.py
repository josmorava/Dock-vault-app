"""Correo de vencimientos: etapas, resumen por persona, interruptor y reintento si el correo falla."""

from io import StringIO

import pytest
from django.core import mail
from django.core.management import call_command

from apps.core import expiry_emails
from apps.core.tests.test_reminders import doc, in_days, note
from apps.users.tests.test_account_security import put_json

pytestmark = pytest.mark.django_db


def run():
    return expiry_emails.send_due_emails()


def test_stages_follow_the_days_left():
    day = in_days(0)
    assert expiry_emails.stage_for(in_days(45), day) == 0
    assert expiry_emails.stage_for(in_days(30), day) == 1
    assert expiry_emails.stage_for(in_days(8), day) == 1
    assert expiry_emails.stage_for(in_days(7), day) == 2
    assert expiry_emails.stage_for(in_days(0), day) == 2
    assert expiry_emails.stage_for(in_days(-1), day) == 3


def test_one_digest_lists_documents_and_notes_and_uses_the_shared_template(user):
    doc(user, "Pasaporte", 20)
    note(user, "Renovar seguro", due_date=in_days(3))
    assert run() == 1
    [message] = mail.outbox
    assert message.to == [user.email]
    assert "2" in message.subject
    html = message.alternatives[0][0]
    assert "Pasaporte" in html and "Renovar seguro" in html
    assert "#ffe600" in html and "cid:docvault-logo" in html  # el mismo estilo del resto de correos
    assert "Pasaporte" in message.body and "/reminders/" in message.body


def test_each_stage_is_sent_once(user):
    document = doc(user, "Cédula", 20)
    assert run() == 1 and run() == 0
    assert len(mail.outbox) == 1
    document.refresh_from_db()
    assert document.expiry_email_stage == 1


def test_a_closer_stage_sends_again_and_a_new_date_starts_over(user):
    document = doc(user, "Licencia", 20)
    run()
    document.expiration_date = in_days(5)
    document.save(update_fields=["expiration_date"])
    assert run() == 1  # entró en la última semana
    document.expiration_date = in_days(-2)
    document.save(update_fields=["expiration_date"])
    assert run() == 1  # venció
    assert run() == 0
    assert "Venció" in mail.outbox[-1].alternatives[0][0]


def test_nothing_is_sent_for_dates_far_away(user):
    doc(user, "Lejos", 90)
    note(user, "Sin fecha")
    assert run() == 0 and not mail.outbox


def test_accounts_that_opted_out_or_unconfirmed_get_nothing(user, create_user):
    doc(user, "A", 3)
    user.notify_expiry_email = False
    user.save()
    other = create_user("sin-confirmar@example.com")
    other.email_verified = False
    other.save()
    doc(other, "B", 3)
    assert run() == 0 and not mail.outbox


def test_turning_the_switch_back_on_sends_what_was_waiting(user):
    doc(user, "A", 3)
    user.notify_expiry_email = False
    user.save()
    run()
    user.notify_expiry_email = True
    user.save()
    assert run() == 1


def test_each_person_gets_their_own_email_in_their_language(user, create_user):
    doc(user, "Mío", 3)
    other = create_user("otro@example.com", language="en-us")
    note(other, "Suyo", due_date=in_days(2))
    assert run() == 2
    by_to = {m.to[0]: m for m in mail.outbox}
    assert "Mío" in by_to[user.email].alternatives[0][0]
    assert "Suyo" not in by_to[user.email].alternatives[0][0]
    assert "Expires" in by_to["otro@example.com"].alternatives[0][0]
    assert "Vence" in by_to[user.email].alternatives[0][0]


def test_a_failed_send_is_retried_the_next_run(user, monkeypatch):
    document = doc(user, "Reintento", 3)

    def boom(**kwargs):
        raise OSError("smtp caído")

    monkeypatch.setattr(expiry_emails.mailer, "send_notice", boom)
    assert run() == 0
    document.refresh_from_db()
    assert document.expiry_email_stage == 0
    monkeypatch.undo()
    assert run() == 1


def test_a_long_list_is_cut_with_a_summary_line(user):
    for index in range(expiry_emails.MAX_ITEMS + 3):
        note(user, f"Nota {index}", due_date=in_days(2))
    assert run() == 1
    assert (
        "3 more" in mail.outbox[0].alternatives[0][0]
        or "3 más" in mail.outbox[0].alternatives[0][0]
    )


def test_accounts_marked_for_deletion_are_skipped(user):
    from django.utils import timezone

    doc(user, "A", 3)
    user.deletion_scheduled_at = timezone.now()
    user.save()
    assert run() == 0


def test_the_command_reports_how_many_were_sent(user):
    doc(user, "A", 3)
    out = StringIO()
    call_command("send_expiry_emails", stdout=out)
    assert "1 correo" in out.getvalue()


def test_the_switch_is_saved_from_settings(client_for, user):
    response = put_json(client_for(user), "/settings/alerts", {"notify_expiry_email": False})
    assert response.status_code in (302, 303)
    user.refresh_from_db()
    assert user.notify_expiry_email is False and user.notify_new_device is True
