import pytest
from django.core.cache import cache
from django.core.files.base import ContentFile
from django.utils import timezone

from apps.documents.models import Category, Document
from apps.notes.models import Note
from apps.users import admin_panel
from apps.users.models import Activity, User
from conftest import post_json

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def clear():
    cache.clear()


def put_json(client, path, payload):
    return client.put(path, data=payload, content_type="application/json")


def props(client, url, inertia_headers):
    return client.get(url, **inertia_headers).json()["props"]


def add_doc(user, name, size):
    doc = Document(
        owner=user,
        name=name,
        category=Category.objects.get(owner=user, code="identity"),
        file_size=size,
    )
    doc.file.save("a.pdf", ContentFile(b"x"), save=True)
    return doc


def test_only_admins_see_the_panel(client_for, user, inertia_headers):
    assert client_for(user).get("/admin-panel/").status_code == 403
    assert client_for(user).get("/admin-panel/activity").status_code == 403
    assert client_for().get("/admin-panel/").status_code == 302


def test_overview_counts_accounts_storage_and_never_names_documents(
    client_for, admin_user, create_user, inertia_headers
):
    ana = create_user("ana@example.com")
    add_doc(ana, "Pasaporte secreto", 5000)
    trashed = add_doc(ana, "Borrado", 2000)
    trashed.deleted_at = timezone.now()
    trashed.save()
    Note.objects.create(owner=ana, title="Mi nota privada")
    create_user("pend@example.com", email_verified=False)
    data = props(client_for(admin_user), "/admin-panel/", inertia_headers)
    stats = data["stats"]
    assert (
        stats["accounts"]["total"] == 3
        and stats["accounts"]["unconfirmed"] == 1
        and stats["accounts"]["admins"] == 1
    )
    assert stats["content"]["documents"] == 2 - 1 and stats["content"]["in_trash"] == 1
    assert stats["storage"]["bytes"] == 7000  # la papelera también ocupa
    row = next(a for a in data["accounts"] if a["email"] == "ana@example.com")
    assert (row["documents"], row["notes"], row["bytes"]) == (2, 1, 7000)
    flat = str(data)
    assert "Pasaporte secreto" not in flat and "Mi nota privada" not in flat


def test_active_means_signed_in_within_30_days(
    client_for, admin_user, create_user, inertia_headers
):
    old, recent = create_user("old@example.com"), create_user("recent@example.com")
    User.objects.filter(pk=old.pk).update(last_login=timezone.now() - timezone.timedelta(days=45))
    User.objects.filter(pk=recent.pk).update(last_login=timezone.now() - timezone.timedelta(days=3))
    active = props(client_for(admin_user), "/admin-panel/", inertia_headers)["stats"]["accounts"]
    assert active["active_30d"] == 2  # el administrador (acaba de entrar) y «recent»


def test_accounts_search_and_pages(client_for, admin_user, create_user, inertia_headers):
    for n in range(30):
        create_user(f"bulk{n}@example.com")
    client = client_for(admin_user)
    first = props(client, "/admin-panel/", inertia_headers)
    assert (
        first["accounts_total"] == 31
        and first["accounts_pages"] == 2
        and len(first["accounts"]) == 25
    )
    assert len(props(client, "/admin-panel/?page=2", inertia_headers)["accounts"]) == 6
    found = props(client, "/admin-panel/?q=bulk7", inertia_headers)
    assert found["accounts_total"] == 1


def seed_activity(user, **kw):
    return Activity.objects.create(owner=user, **kw)


def test_global_activity_hides_titles_and_marks_status(
    client_for, admin_user, user, inertia_headers
):
    client = client_for(admin_user)
    Activity.objects.all().delete()
    seed_activity(
        user,
        action="document_uploaded",
        target_kind="document",
        target_name="Pasaporte secreto",
        ip="10.0.0.1",
        device="Chrome · macOS",
    )
    seed_activity(user, action="login_failed")
    seed_activity(user, action="password_changed")
    data = props(client, "/admin-panel/activity", inertia_headers)
    assert data["total"] == 3 and "Pasaporte secreto" not in str(data)
    by_action = {r["action"]: r for r in data["rows"]}
    assert (
        by_action["document_uploaded"]["status"] == "ok"
        and by_action["document_uploaded"]["kind"] == "Documento"
    )
    assert (
        by_action["login_failed"]["status"] == "failed"
        and by_action["password_changed"]["status"] == "security"
    )


def test_activity_filters(client_for, admin_user, user, create_user, inertia_headers):
    other = create_user("otra@example.com")
    client = client_for(admin_user)
    Activity.objects.all().delete()
    seed_activity(user, action="login")
    seed_activity(other, action="login_failed")
    seed_activity(other, action="note_created")
    assert props(client, f"/admin-panel/activity?user={other.pk}", inertia_headers)["total"] == 2
    assert props(client, "/admin-panel/activity?action=login", inertia_headers)["total"] == 1
    assert props(client, "/admin-panel/activity?status=failed", inertia_headers)["total"] == 1
    assert props(client, "/admin-panel/activity?q=otra", inertia_headers)["total"] == 2
    assert props(client, "/admin-panel/activity?from=2999-01-01", inertia_headers)["total"] == 0
    assert props(client, "/admin-panel/activity?user=not-a-uuid", inertia_headers)["total"] == 0


def test_csv_export_respects_filters_and_neutralizes_formulas(client_for, admin_user, user):
    user.name = "=cmd|calc"
    user.save()
    seed_activity(user, action="login")
    seed_activity(user, action="login_failed")
    response = client_for(admin_user).get("/admin-panel/activity.csv?status=failed")
    text = response.content.decode("utf-8-sig")
    assert (
        response["Content-Type"].startswith("text/csv")
        and "login_failed" in text
        and ",login," not in text
    )
    assert "'=cmd|calc" in text
    assert client_for(user).get("/admin-panel/activity.csv").status_code == 403


def test_suspend_blocks_login_and_closes_sessions(client_for, admin_user, user, test_password):
    victim = client_for(user)
    assert victim.get("/documents/").status_code == 200
    put_json(client_for(admin_user), f"/admin-panel/users/{user.pk}/suspend", {"suspended": True})
    user.refresh_from_db()
    assert not user.is_active and victim.get("/documents/").status_code == 302
    assert (
        post_json(
            client_for(), "/login", {"email": user.email, "password": test_password}
        ).status_code
        == 302
    )
    put_json(client_for(admin_user), f"/admin-panel/users/{user.pk}/suspend", {"suspended": False})
    user.refresh_from_db()
    assert user.is_active


def test_cannot_suspend_yourself_or_the_last_admin(client_for, admin_user):
    put_json(
        client_for(admin_user), f"/admin-panel/users/{admin_user.pk}/suspend", {"suspended": True}
    )
    admin_user.refresh_from_db()
    assert admin_user.is_active


def test_role_changes_keep_at_least_one_admin(client_for, admin_user, user):
    client = client_for(admin_user)
    put_json(client, f"/admin-panel/users/{user.pk}/role", {"is_admin": True})
    user.refresh_from_db()
    assert user.is_admin
    put_json(client, f"/admin-panel/users/{admin_user.pk}/role", {"is_admin": False})
    admin_user.refresh_from_db()
    assert not admin_user.is_admin  # ya había otro administrador
    only = client_for(user)
    put_json(only, f"/admin-panel/users/{user.pk}/role", {"is_admin": False})
    user.refresh_from_db()
    assert user.is_admin  # era el último


def test_members_cannot_use_the_actions(client_for, user, create_user):
    other = create_user("otro@example.com")
    client = client_for(user)
    assert (
        put_json(client, f"/admin-panel/users/{other.pk}/role", {"is_admin": True}).status_code
        == 403
    )
    assert client.post(f"/admin-panel/users/{other.pk}/signout").status_code == 403
    assert client.post(f"/admin-panel/users/{other.pk}/removal").status_code == 403


def test_admin_can_sign_out_and_schedule_removal(client_for, admin_user, user):
    victim = client_for(user)
    client = client_for(admin_user)
    client.post(f"/admin-panel/users/{user.pk}/signout")
    assert victim.get("/documents/").status_code == 302
    client.post(f"/admin-panel/users/{user.pk}/removal")
    user.refresh_from_db()
    assert user.deletion_scheduled_at is not None
    client.delete(f"/admin-panel/users/{user.pk}/removal")
    user.refresh_from_db()
    assert user.deletion_scheduled_at is None
    assert (
        admin_user.activity.filter(
            action__in=["user_signed_out", "user_deletion_scheduled", "user_deletion_cancelled"]
        ).count()
        == 3
    )


def test_removal_refuses_self_and_last_admin(client_for, admin_user):
    client_for(admin_user).post(f"/admin-panel/users/{admin_user.pk}/removal")
    admin_user.refresh_from_db()
    assert admin_user.deletion_scheduled_at is None


def test_status_mapping():
    assert admin_panel.status_of("login_failed") == "failed"
    assert admin_panel.status_of("password_changed") == "security"
    assert admin_panel.status_of("document_uploaded") == "ok"
