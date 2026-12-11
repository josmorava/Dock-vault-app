"""Copias de seguridad (spec 04): volcado, almacenamiento local o en bucket, retención y restauración."""

import os
import subprocess
from datetime import UTC, datetime, timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from apps.core import backup

NOW = datetime(2026, 12, 9, 12, 0, tzinfo=UTC)


@pytest.fixture
def local(settings, tmp_path):
    settings.BACKUP_BUCKET_NAME = ""
    settings.BACKUP_DIR = tmp_path / "backups"
    return settings.BACKUP_DIR


class FakeS3:
    """Un bucket de mentira: guarda claves y fechas para comprobar qué se sube, copia y borra."""

    def __init__(self, files=None):
        self.objects = {}  # (bucket, clave) -> (fecha, bytes)
        for key in files or []:
            self.objects[("files-bucket", key)] = (NOW, 10)
        self.deleted = []

    def upload_file(self, path, bucket, key):
        self.objects[(bucket, key)] = (datetime.now(UTC), os.path.getsize(path))

    def download_file(self, bucket, key, dest):
        open(dest, "wb").write(b"dump")

    def get_paginator(self, _):
        outer = self

        class Pager:
            def paginate(self, Bucket, Prefix=""):
                yield {
                    "Contents": [
                        {"Key": k, "LastModified": w, "Size": s}
                        for (b, k), (w, s) in outer.objects.items()
                        if b == Bucket and k.startswith(Prefix)
                    ]
                }

        return Pager()

    def delete_objects(self, Bucket, Delete):
        for item in Delete["Objects"]:
            self.deleted.append(item["Key"])
            self.objects.pop((Bucket, item["Key"]), None)

    def copy_object(self, Bucket, Key, CopySource):
        self.objects[(Bucket, Key)] = (datetime.now(UTC), 10)

    def get_object(self, Bucket, Key):
        import io

        assert (Bucket, Key) in self.objects
        return {"Body": io.BytesIO(b"contenido")}

    def upload_fileobj(self, body, bucket, key):
        self.objects[(bucket, key)] = (datetime.now(UTC), len(body.read()))


@pytest.fixture
def bucket(settings, monkeypatch):
    settings.BACKUP_BUCKET_NAME = "backups-bucket"
    settings.BACKUP_S3 = {**settings.BACKUP_S3, "files_bucket": "files-bucket"}
    fake = FakeS3(files=["documents/a.png", "documents/b.pdf"])
    monkeypatch.setattr(backup, "client", lambda: fake)
    monkeypatch.setattr(backup, "files_client", lambda: (fake, True))
    return fake


def test_backup_key_is_sortable_and_dated():
    assert backup.backup_key(NOW) == "db/docvault-20261209T120000Z.dump"


def test_expired_keys_drops_old_ones_but_always_keeps_the_latest():
    entries = [
        ("a", NOW - timedelta(days=40)),
        ("b", NOW - timedelta(days=31)),
        ("c", NOW - timedelta(days=2)),
    ]
    assert sorted(backup.expired_keys(entries, 30, NOW)) == ["a", "b"]
    # si TODAS son viejas, la más reciente se queda: nunca se deja sin copias
    only_old = [("a", NOW - timedelta(days=90)), ("b", NOW - timedelta(days=60))]
    assert backup.expired_keys(only_old, 30, NOW) == ["a"]


def test_dump_passes_the_password_in_the_environment_not_in_the_command(monkeypatch, settings):
    seen = {}

    def fake_run(args, **kwargs):
        seen["args"], seen["env"] = args, kwargs["env"]
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    settings.DATABASES["default"]["PASSWORD"] = "secreto-123"
    backup.dump_database("/tmp/x.dump")
    assert seen["args"][0] == "pg_dump" and "--format=custom" in seen["args"]
    assert "secreto-123" not in " ".join(seen["args"])
    assert seen["env"]["PGPASSWORD"] == "secreto-123"


def test_missing_client_or_failure_gives_a_clear_error(monkeypatch):
    def not_found(*a, **k):
        raise FileNotFoundError

    monkeypatch.setattr(subprocess, "run", not_found)
    with pytest.raises(backup.BackupError, match="PostgreSQL 16"):
        backup.run(["pg_dump"], {})
    monkeypatch.setattr(
        subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 1, "", "boom")
    )
    with pytest.raises(backup.BackupError, match="boom"):
        backup.run(["pg_dump"], {})


def test_local_mode_stores_lists_prunes_and_fetches(local, tmp_path):
    dump = tmp_path / "d.dump"
    dump.write_bytes(b"x" * 10)
    where = backup.store(dump, backup.backup_key(NOW))
    assert where.endswith("docvault-20261209T120000Z.dump") and not dump.exists()
    assert [r[0] for r in backup.list_backups()] == ["docvault-20261209T120000Z.dump"]
    # una copia vieja se borra; la reciente no
    old = local / "docvault-viejo.dump"
    old.write_bytes(b"y")
    stamp = (datetime.now(UTC) - timedelta(days=45)).timestamp()
    os.utime(old, (stamp, stamp))
    os.utime(local / "docvault-20261209T120000Z.dump", None)
    assert backup.prune(30) == 1 and not old.exists()
    assert backup.fetch("latest", tmp_path).name == "docvault-20261209T120000Z.dump"
    with pytest.raises(backup.BackupError):
        backup.fetch("no-existe.dump", tmp_path)


def test_bucket_mode_uploads_prunes_and_downloads(bucket, tmp_path):
    dump = tmp_path / "d.dump"
    dump.write_bytes(b"abc")
    key = backup.store(dump, "db/docvault-nuevo.dump")
    assert key == "r2://backups-bucket/db/docvault-nuevo.dump"
    bucket.objects[("backups-bucket", "db/docvault-viejo.dump")] = (NOW - timedelta(days=400), 1)
    assert backup.prune(30) == 1 and bucket.deleted == ["db/docvault-viejo.dump"]
    assert backup.fetch("latest", tmp_path).read_bytes() == b"dump"


def test_sync_files_copies_only_the_missing_ones(bucket):
    bucket.objects[("backups-bucket", "files/documents/a.png")] = (NOW, 10)  # ya estaba
    assert backup.sync_files() == (1, 1)
    assert ("backups-bucket", "files/documents/b.pdf") in bucket.objects
    assert backup.sync_files() == (0, 2)  # segunda vez: nada nuevo


def test_sync_files_needs_a_backup_bucket(local):
    with pytest.raises(backup.BackupError):
        backup.sync_files()


def test_backup_command_stores_the_dump_and_reports(local, monkeypatch):
    def fake_dump(dest):
        dest.write_bytes(b"123")
        return dest

    monkeypatch.setattr(backup, "dump_database", fake_dump)
    out = StringIO()
    call_command("backup_db", stdout=out)
    assert "Copia hecha" in out.getvalue() and len(list(local.glob("*.dump"))) == 1
    listing = StringIO()
    call_command("backup_db", "--list", stdout=listing)
    assert "1 copias" in listing.getvalue()


def test_backup_command_reports_failures_as_command_errors(local, monkeypatch):
    def boom(dest):
        raise backup.BackupError("pg_dump falló: sin conexión")

    monkeypatch.setattr(backup, "dump_database", boom)
    with pytest.raises(CommandError, match="sin conexión"):
        call_command("backup_db")


def test_restore_requires_confirmation_and_calls_pg_restore(local, monkeypatch, tmp_path):
    with pytest.raises(CommandError, match="--yes"):
        call_command("restore_db")
    restored = []
    monkeypatch.setattr(backup, "restore_database", restored.append)
    dump = tmp_path / "copia.dump"
    dump.write_bytes(b"x")
    call_command("restore_db", str(dump), "--yes", stdout=StringIO())
    assert restored == [dump]


def test_sync_files_with_separate_keys_reads_with_the_app_keys_and_writes_with_the_backup_ones(
    bucket, monkeypatch
):
    # claves distintas (lo recomendado): no se puede copiar «por dentro»; se lee y se vuelve a escribir
    monkeypatch.setattr(backup, "files_client", lambda: (bucket, False))
    bucket.copy_object = lambda **kw: pytest.fail("no debe usar copy_object con claves distintas")
    assert backup.sync_files() == (2, 0)
    assert ("backups-bucket", "files/documents/a.png") in bucket.objects


def test_files_client_tells_if_the_keys_are_the_same(settings, monkeypatch):
    monkeypatch.setattr(backup, "_s3", lambda endpoint, access, secret: ("cliente", access))
    base = {
        "access_key": "B",
        "secret_key": "b",
        "endpoint_url": "https://x",
        "files_bucket": "f",
        "files_access_key": "A",
        "files_secret_key": "a",
        "files_endpoint_url": "https://x",
    }
    settings.BACKUP_S3 = base
    assert backup.files_client() == (("cliente", "A"), False)
    settings.BACKUP_S3 = {**base, "files_access_key": "B"}
    assert backup.files_client()[1] is True
    settings.BACKUP_S3 = {**base, "files_access_key": ""}
    with pytest.raises(backup.BackupError):
        backup.files_client()
