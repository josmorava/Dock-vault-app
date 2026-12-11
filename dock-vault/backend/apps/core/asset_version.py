"""Versión de Inertia que incluye el catálogo de traducciones del frontend.

Inertia cambia de página sin recargar: una pestaña abierta antes de `make translations` seguiría con el catálogo
viejo (los textos nuevos saldrían en inglés). Con el nombre del catálogo (lleva un hash) dentro de la versión,
la siguiente navegación de esa pestaña ve que cambió y recarga la página completa.

`INERTIA_VERSION` es un texto «perezoso» (`lazy`): se calcula cada vez que Inertia lo compara, sin tocar los
settings en tiempo de ejecución. El archivo se relee solo si cambió (por su fecha de modificación).
"""

import json

from django.conf import settings
from django.utils.functional import lazy

_cache = {"path": None, "mtime": None, "catalog": ""}


def catalog_name():
    path = settings.BASE_DIR / "translation-stats.json"
    try:
        mtime = path.stat().st_mtime
    except OSError:
        return ""
    if (path, mtime) != (_cache["path"], _cache["mtime"]):
        try:
            catalog = str(json.loads(path.read_text()).get("file", ""))
        except (OSError, ValueError):
            catalog = ""
        _cache.update(path=path, mtime=mtime, catalog=catalog)
    return _cache["catalog"]


def _version(base):
    catalog = catalog_name()
    return f"{base}-{catalog}" if catalog else base


def inertia_version(base):
    return lazy(_version, str)(base)
