"""Etiqueta {% js_translation %}: incluye el catálogo de traducciones del frontend (como Corpus App)."""

import json
import logging

from django import template
from django.conf import settings
from django.utils.translation import gettext as _

register = template.Library()
logger = logging.getLogger(__name__)


@register.inclusion_tag("translation.html", takes_context=False)
def js_translation():
    """Si falta `translation-stats.json` (no se corrió generate_i18n_js) la página sigue funcionando:
    el frontend usa los textos originales en inglés en lugar de romper con un error 500."""
    path = settings.BASE_DIR / "translation-stats.json"
    try:
        stats = json.loads(path.read_text())
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        logger.warning("js_translation: no se pudo leer %s (%s)", path, exc)
        return {"path": None}
    public_path = str(stats["publicPath"]).strip("/")
    return {"path": f"{public_path}/{stats['file']}"}


@register.simple_tag
def meta_description():
    """El texto de `<meta name="description">`, en el idioma de la persona (los textos de las plantillas no se extraen)."""
    return _("Keep your important documents, notes and expiry dates in one private place.")
