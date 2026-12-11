"""Copias de seguridad (spec 04): volcado de PostgreSQL (`pg_dump`) → bucket de respaldo de R2 (o carpeta local).

Los archivos de los documentos ya viven en R2 (el volcado solo guarda la base de datos: texto, categorías, usuarios…).
Con `--files` se copian también al bucket de respaldo, para que borrar o corromper el bucket principal no pierda todo.
Nunca se registra la contraseña de la base ni las claves (la contraseña viaja en PGPASSWORD, no en la línea de comandos).
"""

import os
import shutil
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path

from django.conf import settings

from apps.core.logs import log_ok

DB_PREFIX = "db/"
FILES_PREFIX = "files/"


class BackupError(Exception):
    """Algo impidió hacer o restaurar la copia (mensaje claro para quien ejecuta el comando)."""


def backup_key(now=None):
    stamp = (now or datetime.now(UTC)).strftime("%Y%m%dT%H%M%SZ")
    return f"{DB_PREFIX}docvault-{stamp}.dump"


def _pg_args(command):
    db = settings.DATABASES["default"]
    args = [
        command,
        "-h",
        db["HOST"] or "localhost",
        "-p",
        str(db["PORT"] or 5432),
        "-U",
        db["USER"],
    ]
    return args, db["NAME"], {**os.environ, "PGPASSWORD": db["PASSWORD"] or ""}


def dump_database(dest):
    """`pg_dump` en formato personalizado (comprimido, restaurable con `pg_restore`) hacia `dest`."""
    args, name, env = _pg_args("pg_dump")
    args += ["--format=custom", "--no-owner", "--no-acl", "-d", name, "-f", str(dest)]
    run(args, env)
    return Path(dest)


def restore_database(source):
    """Restaura un `.dump` sobre la base ACTUAL (borra y recrea sus tablas)."""
    args, name, env = _pg_args("pg_restore")
    args += ["--clean", "--if-exists", "--no-owner", "--no-acl", "-d", name, str(source)]
    run(args, env)


def run(args, env):
    try:
        result = subprocess.run(args, env=env, capture_output=True, text=True, check=False)  # noqa: S603
    except FileNotFoundError as error:
        raise BackupError(
            f"No se encontró «{args[0]}»: instala el cliente de PostgreSQL 16."
        ) from error
    if result.returncode != 0:
        raise BackupError(f"{args[0]} falló: {result.stderr.strip()[:500]}")


# ── Almacenamiento: bucket de respaldo (R2) o carpeta local ──────────────────────────────────


def uses_bucket():
    return bool(settings.BACKUP_BUCKET_NAME)


def _s3(endpoint_url, access_key, secret_key):
    import boto3
    from botocore.config import Config

    return boto3.client(
        "s3",
        endpoint_url=endpoint_url,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name="auto",
        config=Config(signature_version="s3v4"),
    )


def client():
    """Cliente del bucket de copias."""
    cfg = settings.BACKUP_S3
    if not (cfg["access_key"] and cfg["secret_key"] and cfg["endpoint_url"]):
        raise BackupError(
            "Faltan las claves o el endpoint de R2 para las copias (ver .env.example)."
        )
    return _s3(cfg["endpoint_url"], cfg["access_key"], cfg["secret_key"])


def files_client():
    """Cliente del bucket de archivos (las claves de la app) y si es el mismo que el de copias: con las mismas
    claves R2 copia por dentro; con claves distintas (lo recomendado) hay que leer con una y escribir con otra."""
    cfg = settings.BACKUP_S3
    if not (cfg["files_access_key"] and cfg["files_secret_key"] and cfg["files_endpoint_url"]):
        raise BackupError("Faltan las claves de R2 de la app (AWS_*) para leer los archivos.")
    same = (cfg["files_access_key"], cfg["files_endpoint_url"]) == (
        cfg["access_key"],
        cfg["endpoint_url"],
    )
    return _s3(cfg["files_endpoint_url"], cfg["files_access_key"], cfg["files_secret_key"]), same


def expired_keys(entries, retention_days, now=None):
    """De `[(clave, fecha)]`, las claves más viejas que `retention_days`. Siempre se conserva la más reciente."""
    limit = (now or datetime.now(UTC)) - timedelta(days=retention_days)
    ordered = sorted(entries, key=lambda e: e[1], reverse=True)
    return [key for key, when in ordered[1:] if when < limit]


def list_backups():
    """`[(clave, fecha, bytes)]` de la más reciente a la más vieja."""
    if uses_bucket():
        rows = []
        paginator = client().get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=settings.BACKUP_BUCKET_NAME, Prefix=DB_PREFIX):
            rows += [(o["Key"], o["LastModified"], o["Size"]) for o in page.get("Contents", [])]
    else:
        folder = Path(settings.BACKUP_DIR)
        rows = [
            (p.name, datetime.fromtimestamp(p.stat().st_mtime, UTC), p.stat().st_size)
            for p in folder.glob("*.dump")
        ]
    return sorted(rows, key=lambda r: r[1], reverse=True)


def store(dump_path, key):
    """Guarda el volcado: sube al bucket de respaldo o lo deja en `backups/`. Devuelve dónde quedó."""
    if uses_bucket():
        client().upload_file(str(dump_path), settings.BACKUP_BUCKET_NAME, key)
        return f"r2://{settings.BACKUP_BUCKET_NAME}/{key}"
    folder = Path(settings.BACKUP_DIR)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / Path(key).name
    shutil.move(str(dump_path), target)  # puede ser otro disco: `replace` fallaría
    return str(target)


def prune(retention_days=None):
    """Borra las copias más viejas que la retención (nunca la última). Devuelve cuántas."""
    days = retention_days if retention_days is not None else settings.BACKUP_RETENTION_DAYS
    rows = list_backups()
    old = expired_keys([(k, w) for k, w, _ in rows], days)
    if uses_bucket() and old:
        client().delete_objects(
            Bucket=settings.BACKUP_BUCKET_NAME, Delete={"Objects": [{"Key": k} for k in old]}
        )
    else:
        for name in old:
            (Path(settings.BACKUP_DIR) / name).unlink(missing_ok=True)
    return len(old)


def fetch(source, workdir):
    """Deja a mano el `.dump` a restaurar: `latest`, una clave del bucket o una ruta de archivo."""
    if source != "latest" and Path(source).is_file():
        return Path(source)
    rows = list_backups()
    if source == "latest":
        if not rows:
            raise BackupError("No hay copias que restaurar.")
        key = rows[0][0]
    else:
        key = source
    if not uses_bucket():
        path = Path(settings.BACKUP_DIR) / Path(key).name
        if not path.is_file():
            raise BackupError(f"No existe la copia «{key}».")
        return path
    dest = Path(workdir) / Path(key).name
    client().download_file(settings.BACKUP_BUCKET_NAME, key, str(dest))
    return dest


def sync_files():
    """Copia al bucket de respaldo los archivos del bucket principal que aún no estén (los nombres no se repiten,
    así que basta con mirar la clave). Devuelve `(copiados, ya_estaban)`."""
    files_bucket = settings.BACKUP_S3["files_bucket"]
    if not (uses_bucket() and files_bucket):
        raise BackupError("Copiar archivos requiere BACKUP_BUCKET_NAME y AWS_STORAGE_BUCKET_NAME.")
    s3 = client()
    source, same_keys = files_client()
    have = set()
    for page in s3.get_paginator("list_objects_v2").paginate(
        Bucket=settings.BACKUP_BUCKET_NAME, Prefix=FILES_PREFIX
    ):
        have |= {o["Key"] for o in page.get("Contents", [])}
    copied = skipped = 0
    for page in source.get_paginator("list_objects_v2").paginate(Bucket=files_bucket):
        for obj in page.get("Contents", []):
            target = FILES_PREFIX + obj["Key"]
            if target in have:
                skipped += 1
                continue
            if same_keys:
                s3.copy_object(
                    Bucket=settings.BACKUP_BUCKET_NAME,
                    Key=target,
                    CopySource={"Bucket": files_bucket, "Key": obj["Key"]},
                )
            else:  # claves distintas: se lee con las de la app y se escribe con las de copias, sin pasar por disco
                body = source.get_object(Bucket=files_bucket, Key=obj["Key"])["Body"]
                s3.upload_fileobj(body, settings.BACKUP_BUCKET_NAME, target)
            copied += 1
    log_ok(
        "backup",
        "files",
        None,
        "archivos copiados al bucket de respaldo",
        copied=copied,
        skipped=skipped,
    )
    return copied, skipped
