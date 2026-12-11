"""URL secreta del panel de administración (como en Legalys y Corpus).

El admin de Django no cuelga de `/admin/` (el primer sitio que prueba cualquier bot) sino de una cadena
hexadecimal larga que solo está en el entorno: `DJANGO_ADMIN_URL_PATH`. Quien no la conoce recibe un 404.

· Desarrollo (`DEBUG=True`): si no se define, se usa `admin` para no estorbar; si se define, se respeta.
· Producción (`DEBUG=False`): es **obligatoria** y debe ser hexadecimal (0-9 a-f) de 16 a 64 caracteres.

Generar una:  python -c "import secrets; print(secrets.token_hex(16))"
"""

import re

from django.core.exceptions import ImproperlyConfigured

DEV_DEFAULT = "admin"
SAFE_CHARS = re.compile(
    r"[A-Za-z0-9_-]+"
)  # sin barras ni espacios: tiene que ser un solo tramo de la URL
PRODUCTION_FORMAT = re.compile(r"[0-9a-fA-F]{16,64}")
HELP = 'Generar una: python -c "import secrets; print(secrets.token_hex(16))"'


def resolve_admin_url_path(raw: str | None, debug: bool) -> str:
    """Devuelve el tramo de URL del admin (sin barras) o lanza `ImproperlyConfigured` si no es válido."""
    value = (raw or "").strip().strip("/")
    if not value:
        if debug:
            return DEV_DEFAULT
        raise ImproperlyConfigured(
            f"Con DEBUG=False hace falta DJANGO_ADMIN_URL_PATH (cadena hexadecimal de 16 a 64 caracteres). {HELP}"
        )
    if not SAFE_CHARS.fullmatch(value):
        raise ImproperlyConfigured(
            "DJANGO_ADMIN_URL_PATH solo admite letras, números, guion y guion bajo (sin barras ni espacios)."
        )
    if not debug and not PRODUCTION_FORMAT.fullmatch(value):
        raise ImproperlyConfigured(
            f"Con DEBUG=False, DJANGO_ADMIN_URL_PATH debe ser hexadecimal (0-9 a-f) de 16 a 64 caracteres. {HELP}"
        )
    return value
