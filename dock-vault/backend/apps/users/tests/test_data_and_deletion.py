import io
import json
import zipfile
from datetime import timedelta

import pytest
from django.core import mail
from django.core.cache import cache
from django.core.files.base import ContentFile
from django.utils import timezone

from apps.documents.models import Category, Document
from apps.notes.models import Note
from apps.users import accounts
from apps.users.models import User
from conftest import post_json

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def setup(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    cache.clear()


def add_doc(
    user, name="Pasaporte", filename="pasaporte.pdf", data=b"%PDF-1.4", category="identity"
):
    doc = Document(
        owner=user,
        name=name,
        category=Category.objects.get(owner=user, code=category),
        file_type="application/pdf",
        file_size=len(data),
    )
    doc.file.save(filename, ContentFile(data), save=True)
    return doc


def unzip(response):
    return zipfile.ZipFile(io.BytesIO(b"".join(response.streaming_content)))


# ── Exportar ─────────────────────────────────────────────────────────────────────────────


def test_the_zip_has_documents_notes_data_and_readme(client_for, user):
    add_doc(user)
    add_doc(user, "Otro", "pasaporte.pdf", b"%PDF-otro", "health")
    Note.objects.create(owner=user, title="Renovar", content="Llevar fotos")
    response = client_for(user).get("/settings/export")
    assert (
        response["Content-Type"] == "application/zip"
        and "attachment" in response["Content-Disposition"]
    )
    archive = unzip(response)
    names = archive.namelist()
    assert "data.json" in names and "README.txt" in names and "notes/Renovar.md" in names
    files = [n for n in names if n.startswith("documents/")]
    assert len(files) == 2 and len({n.lower() for n in files}) == 2  # nombres repetidos no se pisan
    assert any(archive.read(n) == b"%PDF-otro" for n in files)
    data = json.loads(archive.read("data.json"))
    assert {d["name"] for d in data["documents"]} == {"Pasaporte", "Otro"} and data["notes"][0][
        "title"
    ] == "Renovar"
    assert "Llevar fotos" in archive.read("notes/Renovar.md").decode()
    assert archive.testzip() is None


def test_the_export_only_contains_your_own_data_and_skips_the_trash(client_for, user, create_user):
    add_doc(create_user("ajeno@example.com"), "Ajeno")
    gone = add_doc(user, "Borrado")
    gone.deleted_at = timezone.now()
    gone.save()
    add_doc(user, "Mío")
    data = json.loads(unzip(client_for(user).get("/settings/export")).read("data.json"))
    assert [d["name"] for d in data["documents"]] == ["Mío"]


def test_the_export_is_limited_to_one_per_hour_and_logged(client_for, user):
    client = client_for(user)
    assert client.get("/settings/export").status_code == 200
    assert client.get("/settings/export").status_code == 302
    assert user.activity.filter(action="data_exported").count() == 1


def test_a_missing_file_does_not_break_the_export(client_for, user):
    doc = add_doc(user)
    doc.file.storage.delete(doc.file.name)
    data = json.loads(unzip(client_for(user).get("/settings/export")).read("data.json"))
    assert data["missing_files"] == [str(doc.id)]


def test_anonymous_cannot_export(client_for):
    assert client_for().get("/settings/export").status_code == 302


# ── Eliminar la cuenta ───────────────────────────────────────────────────────────────────


def test_deleting_needs_the_password(client_for, user):
    post_json(client_for(user), "/settings/account/delete", {"password": "mal"})
    user.refresh_from_db()
    assert user.deletion_scheduled_at is None


def test_it_schedules_14_days_signs_out_and_emails(client_for, user, test_password):
    client = client_for(user)
    response = post_json(client, "/settings/account/delete", {"password": test_password})
    assert response.status_code == 302 and response["Location"] == "/login"
    user.refresh_from_db()
    days = (user.deletion_scheduled_at - timezone.now()).days
    assert 13 <= days <= 14
    assert client.get("/documents/").status_code == 302  # sin sesión
    assert len(mail.outbox) == 1 and mail.outbox[0].to == [user.email]
    assert user.activity.filter(action="deletion_requested").exists()


def test_the_last_administrator_cannot_delete_themselves(client_for, admin_user, test_password):
    post_json(client_for(admin_user), "/settings/account/delete", {"password": test_password})
    admin_user.refresh_from_db()
    assert admin_user.deletion_scheduled_at is None


def test_an_admin_can_delete_when_another_admin_exists(
    client_for, admin_user, create_user, test_password
):
    create_user("otro-admin@example.com", is_admin=True)
    post_json(client_for(admin_user), "/settings/account/delete", {"password": test_password})
    admin_user.refresh_from_db()
    assert admin_user.deletion_scheduled_at is not None


def test_after_the_deadline_everything_is_erased_including_files(
    client_for, user, create_user, django_capture_on_commit_callbacks
):
    doc = add_doc(user)
    trashed = add_doc(user, "Borrado", "b.pdf")
    trashed.deleted_at = timezone.now()
    trashed.save()
    Note.objects.create(owner=user, title="n")
    keep = create_user("queda@example.com")
    keep_doc = add_doc(keep, "Queda")
    storage, paths = doc.file.storage, [doc.file.name, trashed.file.name]
    user.deletion_scheduled_at = timezone.now() - timedelta(minutes=1)
    user.save()
    with django_capture_on_commit_callbacks(execute=True):
        assert accounts.delete_due() == 1
    assert (
        not User.objects.filter(pk=user.pk).exists()
        and not Document.all_objects.filter(owner_id=user.pk).exists()
    )
    assert not any(storage.exists(p) for p in paths)
    assert Document.objects.filter(pk=keep_doc.pk).exists() and storage.exists(keep_doc.file.name)
    assert mail.outbox and mail.outbox[-1].to == [user.email]


def test_before_the_deadline_nothing_is_erased(user):
    user.deletion_scheduled_at = timezone.now() + timedelta(days=3)
    user.save()
    assert accounts.delete_due() == 0 and User.objects.filter(pk=user.pk).exists()


def test_the_last_admin_is_never_erased_by_the_job(admin_user):
    admin_user.deletion_scheduled_at = timezone.now() - timedelta(days=1)
    admin_user.save()
    assert accounts.delete_due() == 0 and User.objects.filter(pk=admin_user.pk).exists()


def test_unconfirmed_accounts_are_cleaned_after_7_days(create_user):
    old = create_user("viejo@example.com", email_verified=False)
    fresh = create_user("nuevo@example.com", email_verified=False)
    confirmed = create_user("ok@example.com")
    User.objects.filter(pk__in=[old.pk, confirmed.pk]).update(
        date_joined=timezone.now() - timedelta(days=8)
    )
    assert accounts.purge_unverified() == 1
    assert not User.objects.filter(pk=old.pk).exists()
    assert User.objects.filter(pk__in=[fresh.pk, confirmed.pk]).count() == 2


def test_the_purge_command_runs_the_account_jobs(create_user):
    from django.core.management import call_command

    user = create_user("fin@example.com")
    create_user("admin2@example.com", is_admin=True)
    user.deletion_scheduled_at = timezone.now() - timedelta(minutes=1)
    user.save()
    out = io.StringIO()
    call_command("purge_trash", stdout=out)
    assert "1 eliminadas" in out.getvalue() and not User.objects.filter(pk=user.pk).exists()
