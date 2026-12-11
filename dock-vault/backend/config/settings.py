"""Configuración de DocVault.

Valores sensibles y por entorno: variables de entorno (nunca versionadas). Detalle: `docs/02-TRD.md`.
"""

from datetime import timedelta
from pathlib import Path

import environ
from django.core.exceptions import ImproperlyConfigured

from apps.core.asset_version import inertia_version

from .admin_url import resolve_admin_url_path

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env")  # solo hace algo si se corre fuera de Docker

# ─── Núcleo ──────────────────────────────────────────────────────────────────────────────
DEBUG = env.bool("DEBUG", default=False)

SECRET_KEY = env("DJANGO_SECRET_KEY", default="")
if DEBUG and not SECRET_KEY:
    SECRET_KEY = "dev-only-insecure-key-do-not-use-in-production"
if not DEBUG and (len(SECRET_KEY) < 32 or SECRET_KEY.startswith("change-me")):
    raise ImproperlyConfigured(
        "Con DEBUG=False hace falta una DJANGO_SECRET_KEY real (32+ caracteres, no la de ejemplo)."
    )

# URL secreta del panel de administración (hexadecimal larga; obligatoria con DEBUG=False). Ver config/admin_url.py
ADMIN_URL_PATH = resolve_admin_url_path(env("DJANGO_ADMIN_URL_PATH", default=""), DEBUG)

# En desarrollo Django tapa la página 404 de la app con su página técnica. Con esto (activo por defecto cuando
# DEBUG=True) se ve la misma 404 que en producción; ponlo en False para volver a la técnica (lista de URL).
SHOW_ERROR_PAGES = DEBUG and env.bool("SHOW_ERROR_PAGES", default=True)

ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",  # lookup `unaccent` para la búsqueda sin acentos
    "inertia",
    "django_vite",
    "axes",
    "apps.core",
    "apps.users",
    "apps.documents",
    "apps.notes",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "apps.core.middleware.LocaleMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",
    "inertia.middleware.InertiaMiddleware",
    "apps.core.middleware.SessionActivityMiddleware",
    "apps.core.middleware.EmailVerifiedMiddleware",
    "apps.core.middleware.LoginNextMiddleware",
    "apps.core.middleware.SharedPropsMiddleware",
    "apps.core.middleware.BrandedNotFoundMiddleware",
]

if not DEBUG:  # en producción WhiteNoise sirve los estáticos recopilados (collectstatic)
    MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.template.context_processors.i18n",  # LANGUAGE_CODE para el catálogo JS
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# ─── Base de datos ───────────────────────────────────────────────────────────────────────
DATABASES = {
    "default": env.db("DATABASE_URL", default="postgres://docvault:docvault@db:5432/docvault"),
}
DATABASES["default"]["ATOMIC_REQUESTS"] = True  # cada petición es una transacción

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ─── Autenticación ───────────────────────────────────────────────────────────────────────
AUTH_USER_MODEL = "users.User"

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "apps.users.validators.PasswordComplexityValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]

LOGIN_URL = "/login"

# ─── Idiomas y traducciones (.po por app, igual que Corpus App) ──────────────────────────
LANGUAGE_CODE = "es"
LANGUAGES = [("es", "Español"), ("en-us", "English")]
TIME_ZONE = "America/Panama"
USE_I18N = True
USE_TZ = True
LANGUAGE_COOKIE_NAME = "user_language"
LANGUAGE_COOKIE_AGE = 60 * 60 * 24 * 365

LOCALE_PATHS = [BASE_DIR / "locale"]  # textos globales que no son de ninguna app
APP_LOCALES = ["core", "users", "documents", "notes"]
for _app in APP_LOCALES:
    _app_locale = BASE_DIR / "apps" / _app / "locale"
    if _app_locale.exists():
        LOCALE_PATHS.append(_app_locale)

# Apps cuyos djangojs.po forman el catálogo de traducciones del frontend (`generate_i18n_js`)
JS_INFO_DICT = {"packages": tuple(f"apps.{_app}" for _app in APP_LOCALES)}
# Carpeta del frontend de la que se extraen los textos de los .vue (montada en Docker)
FRONTEND_SRC_DIR = Path(env("FRONTEND_SRC_DIR", default=str(BASE_DIR.parent / "frontend" / "src")))

# ─── Estáticos (Vite + WhiteNoise) ───────────────────────────────────────────────────────
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

# `npm run build` escribe en backend/static/vite (outDir de Vite); collectstatic lo copia a STATIC_ROOT.
DJANGO_VITE = {
    "default": {
        "dev_mode": DEBUG,
        "dev_server_host": "localhost",
        "dev_server_port": 5173,
        "static_url_prefix": "vite",
        "manifest_path": STATIC_ROOT / "vite" / "manifest.json",
    }
}

# ─── Archivos de usuario (Cloudflare R2 / compatible S3; disco local en desarrollo) ──────
USE_S3_STORAGE = env.bool("USE_S3_STORAGE", default=False)
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        if DEBUG
        else "utils.static_storage.ViteFriendlyStorage"
    },
}
# Caché de un año para lo que lleva huella en el nombre (Vite y collectstatic); ver utils/static_storage.py
WHITENOISE_IMMUTABLE_FILE_TEST = r"/vite/assets/|\.[0-9a-f]{12}\."
if USE_S3_STORAGE:
    STORAGES["default"] = {"BACKEND": "storages.backends.s3.S3Storage"}
    AWS_ACCESS_KEY_ID = env("AWS_ACCESS_KEY_ID", default="")
    AWS_SECRET_ACCESS_KEY = env("AWS_SECRET_ACCESS_KEY", default="")
    AWS_STORAGE_BUCKET_NAME = env("AWS_STORAGE_BUCKET_NAME", default="")
    AWS_S3_ENDPOINT_URL = env("AWS_S3_ENDPOINT_URL", default="")
    AWS_S3_REGION_NAME = env("AWS_S3_REGION_NAME", default="auto")  # R2 solo acepta «auto»
    AWS_S3_SIGNATURE_VERSION = "s3v4"  # firma que exige R2 para las URL temporales
    AWS_QUERYSTRING_AUTH = True  # el bucket es privado: URLs firmadas
    AWS_QUERYSTRING_EXPIRE = 300  # 5 minutos
    AWS_DEFAULT_ACL = None
else:
    MEDIA_URL = "media/"
    MEDIA_ROOT = BASE_DIR / "mediafiles"

# ─── Copias de seguridad (`make backup`) ───────────────────────────────────────
# Sin bucket: se guardan en la carpeta `backups/` (solo sirve en la misma máquina). Con bucket: se suben a un
# bucket de R2 DISTINTO al de los archivos, con las mismas claves de R2 (o con las BACKUP_* si son otras).
BACKUP_BUCKET_NAME = env("BACKUP_BUCKET_NAME", default="")
BACKUP_RETENTION_DAYS = env.int("BACKUP_RETENTION_DAYS", default=30)
BACKUP_DIR = BASE_DIR / "backups"
BACKUP_S3 = {
    "access_key": env("BACKUP_ACCESS_KEY_ID", default=env("AWS_ACCESS_KEY_ID", default="")),
    "secret_key": env("BACKUP_SECRET_ACCESS_KEY", default=env("AWS_SECRET_ACCESS_KEY", default="")),
    "endpoint_url": env("BACKUP_S3_ENDPOINT_URL", default=env("AWS_S3_ENDPOINT_URL", default="")),
    "files_bucket": env("AWS_STORAGE_BUCKET_NAME", default=""),
    # claves de la app (leen el bucket de archivos; las de arriba, con un token propio, solo escriben en el de copias)
    "files_access_key": env("AWS_ACCESS_KEY_ID", default=""),
    "files_secret_key": env("AWS_SECRET_ACCESS_KEY", default=""),
    "files_endpoint_url": env("AWS_S3_ENDPOINT_URL", default=""),
}

MAX_UPLOAD_SIZE_MB = env.int("MAX_UPLOAD_SIZE_MB", default=25)
ALLOWED_UPLOAD_EXTENSIONS = [
    ".jpg",
    ".jpeg",
    ".png",
    ".heic",
    ".pdf",
    ".doc",
    ".docx",
    ".xls",
    ".xlsx",
]

# ─── Inertia ─────────────────────────────────────────────────────────────────────────────
INERTIA_LAYOUT = "index.html"
# cambia en cada despliegue para refrescar clientes; lleva además el catálogo de traducciones (asset_version.py)
INERTIA_VERSION = inertia_version(env("INERTIA_VERSION", default="1.0"))

# Inertia/axios leen la cookie XSRF-TOKEN y envían la cabecera X-XSRF-TOKEN
CSRF_COOKIE_NAME = "XSRF-TOKEN"
CSRF_HEADER_NAME = "HTTP_X_XSRF_TOKEN"

# ─── Sesiones ────────────────────────────────────────────────────────────────────────────
SESSION_ENGINE = "django.contrib.sessions.backends.db"
SESSION_COOKIE_AGE = env.int(
    "SESSION_COOKIE_AGE_SECONDS", default=60 * 60 * 24 * 7
)  # máximo absoluto
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
# Inactividad: minutos por defecto (cada usuario puede cambiarlo en Ajustes → Seguridad)
DEFAULT_SESSION_TIMEOUT_MINUTES = env.int("DEFAULT_SESSION_TIMEOUT_MINUTES", default=30)
SESSION_ACTIVITY_UPDATE_SECONDS = 60  # como mucho una escritura por minuto

# ─── Papelera, actividad y dispositivos ────────────────────────────────────────
TRASH_RETENTION_DAYS = (
    30  # lo borrado se elimina para siempre a los 30 días (`manage.py purge_trash`)
)
ACTIVITY_RETENTION_DAYS = env.int("ACTIVITY_RETENTION_DAYS", default=180)
USE_X_FORWARDED_FOR = env.bool(
    "USE_X_FORWARDED_FOR", default=False
)  # solo detrás de un proxy de confianza
# Botón «Contraseña temporal» del admin en Ajustes → Usuarios. Solo existe con DEBUG=True: con DEBUG=False queda
# apagado aunque la variable diga lo contrario (el restablecimiento por correo lo reemplaza en producción).
ALLOW_ADMIN_PASSWORD_RESET = DEBUG and env.bool("ALLOW_ADMIN_PASSWORD_RESET", default=True)

# Registro de cuentas nuevas: solo si esta variable está en True (por defecto cerrado). Además, el administrador puede
# pausarlo desde Ajustes sin tocar la configuración del servidor (`SiteSettings.signup_paused`).
# Versión de los términos y la política de privacidad que se aceptan al registrarse (se sube al cambiarlos).
STORAGE_PLAN_GB = env.int(
    "STORAGE_PLAN_GB", default=10
)  # lo que incluye el plan de almacenamiento (referencia en el panel)
LEGAL_CONTACT_EMAIL = env(
    "LEGAL_CONTACT_EMAIL", default=""
)  # contacto que se muestra en términos y privacidad
TERMS_VERSION = "2026-12-11"
SIGNUP_MAX_PER_EMAIL = 3  # intentos de alta por hora con el mismo correo
# Cloudflare Turnstile (anti-robots): con las dos claves vacías queda desactivado.
TURNSTILE_SITE_KEY = env("TURNSTILE_SITE_KEY", default="")
TURNSTILE_SECRET_KEY = env("TURNSTILE_SECRET_KEY", default="")
EMAIL_VERIFY_MAX_AGE = 24 * 3600  # el enlace de confirmación del correo
NEW_DEVICE_ALERT_MAX_AGE = 48 * 3600  # el enlace «No fui yo»
VERIFY_RESEND_MAX_PER_HOUR = 3
UNVERIFIED_ACCOUNT_DAYS = 7  # las cuentas sin confirmar se borran a los 7 días
ACCOUNT_DELETION_GRACE_DAYS = 14
EXPORT_MAX_PER_HOUR = 1
DEVICE_COOKIE_NAME = "dv_device"
DEVICE_COOKIE_AGE = 400 * 24 * 3600

# Verificación en dos pasos: navegador de confianza, intentos por inicio de sesión y por hora
TWO_FACTOR_COOKIE_NAME = "dv_2fa"
TWO_FACTOR_TRUST_DAYS = 30
TWO_FACTOR_PENDING_SECONDS = 600
TWO_FACTOR_MAX_FAILS = 5
TWO_FACTOR_MAX_PER_QUARTER = 10
ALLOW_SIGNUP = env.bool("ALLOW_SIGNUP", default=False)
SIGNUP_MAX_PER_IP = 5  # cuentas nuevas por hora desde una misma IP

# Caché compartida entre procesos (tabla `django_cache` en PostgreSQL): el límite de solicitudes de contraseña
# cuenta igual con varios workers de gunicorn. La tabla la crea la migración `core.0002_cache_table`.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "django_cache",
    }
}

# ─── Correo (restablecer contraseña) ───────────────────────────────────────────────────
# Con EMAIL_HOST (p. ej. smtp.resend.com) se envía por SMTP; sin él, el correo se imprime en la consola del servidor
# (así se prueba en local sin enviar nada). Las credenciales van solo en variables de entorno.
EMAIL_HOST = env("EMAIL_HOST", default="")
EMAIL_PORT = env.int("EMAIL_PORT", default=587)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=True)
EMAIL_TIMEOUT = 10
EMAIL_BACKEND = (
    "django.core.mail.backends.smtp.EmailBackend"
    if EMAIL_HOST
    else "django.core.mail.backends.console.EmailBackend"
)
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="DocVault <no-reply@localhost>")
SITE_URL = env("SITE_URL", default="").rstrip(
    "/"
)  # base de los enlaces de los correos; vacío = el de la petición
PASSWORD_RESET_TIMEOUT = (
    15
    * 60  # el enlace del correo vale 15 minutos (y un solo uso: al cambiar la contraseña deja de valer)
)
PASSWORD_RESET_MAX_PER_EMAIL = 3  # solicitudes por hora para un mismo correo
PASSWORD_RESET_MAX_PER_IP = 10  # y por IP

# ─── Seguridad ───────────────────────────────────────────────────────────────────────────
X_FRAME_OPTIONS = "DENY"
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=True)
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

# django-axes: 5 fallos del mismo usuario desde la misma IP → bloqueo de 1 hora.
# Detrás de un proxy hay que indicar cuántos proxies hay (AXES_PROXY_COUNT) para leer la IP real.
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = timedelta(hours=1)
AXES_LOCKOUT_PARAMETERS = [["username", "ip_address"]]
# authenticate(username=<email>) → la clave de las credenciales es «username» (por defecto axes usaría «email»)
AXES_USERNAME_FORM_FIELD = "username"
AXES_RESET_ON_SUCCESS = True
AXES_LOCKOUT_CALLABLE = "apps.core.views.lockout"
AXES_IPWARE_PROXY_COUNT = env.int("AXES_PROXY_COUNT", default=0)
if AXES_IPWARE_PROXY_COUNT:
    AXES_IPWARE_META_PRECEDENCE_ORDER = ["HTTP_X_FORWARDED_FOR", "REMOTE_ADDR"]

# ─── Registro en consola (formato de Legalys: ver apps/core/logs.py y docs/02-TRD.md §12) ───
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"console": {"format": "%(asctime)s %(levelname)s %(message)s"}},
    "filters": {"request_context": {"()": "apps.core.logs.RequestContextFilter"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "console"}},
    "loggers": {
        "docvault": {"handlers": ["console"], "level": "INFO", "propagate": True},
        # Con DEBUG apagado Django no escribe en consola las excepciones sin controlar: aquí se registran siempre,
        # con la traza, para poder saber dónde y cuándo falló algo.
        "django.request": {
            "handlers": ["console"],
            "level": "ERROR",
            "propagate": False,
            "filters": ["request_context"],
        },
        "django.security": {"handlers": ["console"], "level": "WARNING", "propagate": False},
    },
}

# ─── Miniaturas de Word/Excel con LibreOffice ─────────────────────────────────
# Si LibreOffice no está instalado (o esto es False) se usa la aproximación dibujada con Pillow.
OFFICE_THUMBNAILS_WITH_LIBREOFFICE = env.bool("OFFICE_THUMBNAILS_WITH_LIBREOFFICE", default=True)

# ─── Avisos: notificaciones push (Web Push con VAPID) ─────────────────────────
# Sin las dos claves la app funciona igual, pero no envía avisos al teléfono ni muestra la opción en Ajustes.
# Se generan una vez por entorno; la privada nunca se imprime ni se versiona.
VAPID_PUBLIC_KEY = env("VAPID_PUBLIC_KEY", default="")
VAPID_PRIVATE_KEY = env("VAPID_PRIVATE_KEY", default="")
VAPID_SUBJECT = env("VAPID_SUBJECT", default="mailto:admin@localhost")

# ─── Monitoreo ───────────────────────────────────────────────────────────────────────────
SENTRY_DSN = env("SENTRY_DSN", default="")
if SENTRY_DSN:
    import sentry_sdk

    sentry_sdk.init(dsn=SENTRY_DSN, send_default_pii=False, traces_sample_rate=0.0)

# ─── Páginas de error (Inertia) ──────────────────────────────────────────────────────────
HANDLER_ERRORS_AS_INERTIA = True
