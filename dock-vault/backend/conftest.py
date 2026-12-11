import json

import pytest
from django.test import Client

TEST_PASSWORD = (
    "Prueba-Solo-Tests-2026!"  # valor propio de las pruebas; nunca la contraseña de demo
)


@pytest.fixture(autouse=True)
def media_in_tmp(settings, tmp_path):
    """Los archivos que suben las pruebas van a una carpeta temporal, nunca a mediafiles/."""
    settings.MEDIA_ROOT = tmp_path / "media"
    # Aunque el entorno use Cloudflare R2 (USE_S3_STORAGE=True), las pruebas NUNCA tocan el bucket real
    settings.USE_S3_STORAGE = False
    settings.STORAGES = {
        **settings.STORAGES,
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    }


@pytest.fixture(autouse=True)
def no_libreoffice(settings):
    """LibreOffice tarda segundos por archivo: las pruebas usan la miniatura aproximada, salvo las de
    `test_libreoffice.py`, que lo activan."""
    settings.OFFICE_THUMBNAILS_WITH_LIBREOFFICE = False


@pytest.fixture(autouse=True)
def fast_hasher(settings):
    # Argon2 es lento a propósito; en las pruebas se usa un hasher rápido
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


@pytest.fixture
def test_password():
    return TEST_PASSWORD


@pytest.fixture
def create_user(db, test_password):
    from apps.users.models import User

    counter = {"n": 0}

    def factory(email=None, **extra):
        counter["n"] += 1
        email = email or f"user{counter['n']}@example.com"
        return User.objects.create_user(
            username=email,
            email=email,
            password=test_password,
            name=extra.pop("name", "Test"),
            **extra,
        )

    return factory


@pytest.fixture
def user(create_user):
    return create_user("user@example.com")


@pytest.fixture
def admin_user(create_user):
    return create_user("admin@example.com", is_admin=True)


@pytest.fixture
def client_for(db):
    def make(logged_user=None):
        client = Client()
        if logged_user is not None:
            client.force_login(logged_user)
            session = client.session
            import time

            session["last_activity"] = time.time()
            session.save()
        return client

    return make


@pytest.fixture
def auto_login_user(user, client_for):
    return client_for(user)


@pytest.fixture
def inertia_headers(settings):
    """Cabeceras para pedir la página como lo hace Inertia (respuesta JSON en vez de HTML)."""
    return {"HTTP_X_INERTIA": "true", "HTTP_X_INERTIA_VERSION": settings.INERTIA_VERSION}


def post_json(client, url, data, method="post", **extra):
    return getattr(client, method)(
        url, data=json.dumps(data), content_type="application/json", **extra
    )
