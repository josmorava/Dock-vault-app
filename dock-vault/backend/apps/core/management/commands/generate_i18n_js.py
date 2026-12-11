"""Genera el archivo JavaScript con las traducciones del frontend (portado de Corpus App).

Une los `djangojs.po` compilados de todas las apps de `JS_INFO_DICT` en un solo catálogo que define
`gettext`, `ngettext`, `interpolate`… en `window`. Uso: manage.py generate_i18n_js static/js/translation
"""

import json
import uuid

from django.conf import settings
from django.core.management.base import BaseCommand
from django.template import Context, Engine
from django.utils.translation.trans_real import DjangoTranslation
from django.views.i18n import JavaScriptCatalog, get_formats

JS_CATALOG_TEMPLATE = r"""
{% autoescape off %}
(function(globals) {
  // Prioridad: 1) idioma inyectado por Django (window.__DJANGO_LANG__), 2) navegador, 3) 'en'.
  var activeLang = globals.__DJANGO_LANG__ || navigator.language || navigator.userLanguage || 'en';
  activeLang = activeLang.substring(0, 2);
  var django = globals.django || (globals.django = {});
  var plural = {{ plural }};
  django.pluralidx = function(n) {
    var v = plural[activeLang];
    if (v) {
      if (typeof(v) == 'boolean') {
        return v ? 1 : 0;
      } else {
        return (new Function('n', 'return Number(' + v + ')'))(n);
      }
    } else {
      return (n == 1) ? 0 : 1;
    }
  };
  /* gettext library */
  django.catalog = django.catalog || {};
  {% if catalog_str %}
  var newcatalog = {{ catalog_str }};
  for (var ln in newcatalog) {
    django.catalog[ln] = newcatalog[ln];
  }
  {% endif %}
  if (!django.jsi18n_initialized) {
    django.setlang = function(lang) {
      if (lang) { activeLang = lang.substring(0, 2); }
    };
    django.gettext = function(msgid) {
      var lnCatalog = django.catalog[activeLang];
      if (lnCatalog) {
        var value = lnCatalog[msgid];
        if (typeof(value) != 'undefined') {
          return (typeof(value) == 'string') ? value : value[0];
        }
      }
      return msgid;
    };
    django.ngettext = function(singular, plural, count) {
      var lnCatalog = django.catalog[activeLang];
      if (lnCatalog) {
        var value = lnCatalog[singular];
        if (typeof(value) != 'undefined') {
          return value.constructor === Array ? value[django.pluralidx(count)] : value;
        }
      }
      return (count == 1) ? singular : plural;
    };
    django.gettext_noop = function(msgid) { return msgid; };
    django.pgettext = function(context, msgid) {
      var value = django.gettext(context + '\x04' + msgid);
      if (value.indexOf('\x04') != -1) { value = msgid; }
      return value;
    };
    django.npgettext = function(context, singular, plural, count) {
      var value = django.ngettext(context + '\x04' + singular, context + '\x04' + plural, count);
      if (value.indexOf('\x04') != -1) { value = django.ngettext(singular, plural, count); }
      return value;
    };
    django.interpolate = function(fmt, obj, named) {
      if (named) {
        return fmt.replace(/%\(\w+\)s/g, function(match) { return String(obj[match.slice(2, -2)]); });
      } else {
        return fmt.replace(/%s/g, function(match) { return String(obj.shift()); });
      }
    };
    /* formatting library */
    django.formats = {{ formats_str }};
    django.get_format = function(format_type) {
      var value = django.formats[format_type];
      return (typeof(value) == 'undefined') ? format_type : value;
    };
    /* add to global namespace */
    globals.setlang = django.setlang;
    globals.pluralidx = django.pluralidx;
    globals.gettext = django.gettext;
    globals.ngettext = django.ngettext;
    globals.gettext_noop = django.gettext_noop;
    globals.pgettext = django.pgettext;
    globals.npgettext = django.npgettext;
    globals.interpolate = django.interpolate;
    globals.get_format = django.get_format;
    django.jsi18n_initialized = true;
  }
}(this));
{% endautoescape %}
"""


def js_language_codes():
    """Idiomas con catálogo: todos menos el inglés (el inglés es el msgid y no necesita traducción)."""
    return sorted(
        {code.split("-")[0] for code, _name in settings.LANGUAGES if code.split("-")[0] != "en"}
    )


class Command(BaseCommand):
    help = "Genera el archivo JavaScript de traducciones del frontend"

    def add_arguments(self, parser):
        parser.add_argument(
            "path", help="Carpeta de salida, relativa a BASE_DIR (p. ej. static/js/translation)"
        )

    def handle(self, *args, **options):
        out_dir = settings.BASE_DIR / options["path"]
        out_dir.mkdir(parents=True, exist_ok=True)
        for old in out_dir.glob("translation-*.js"):
            old.unlink()

        file_name = f"translation-{uuid.uuid4().hex[:12]}.js"
        (out_dir / file_name).write_text(self.render_catalog(), encoding="utf-8")
        stats = {
            "status": "done",
            "file": file_name,
            "publicPath": "/" + options["path"].replace("static/", "", 1),
        }
        (settings.BASE_DIR / "translation-stats.json").write_text(json.dumps(stats))
        self.stdout.write(f"Catálogo JS escrito en {out_dir / file_name}")

    def render_catalog(self):
        class InlineCatalog(JavaScriptCatalog):
            def render_to_str(self):
                paths = self.get_paths(settings.JS_INFO_DICT["packages"])
                catalog, plural = {}, {}
                for code in js_language_codes():
                    self.translation = DjangoTranslation(code, domain=self.domain, localedirs=paths)
                    cat, pl = self.get_catalog(), self.get_plural()
                    if cat:
                        catalog[code] = cat
                    if pl:
                        plural[code] = pl
                context = Context(
                    {
                        "catalog_str": json.dumps(catalog, sort_keys=True, indent=2),
                        "formats_str": json.dumps(get_formats(), sort_keys=True, indent=2),
                        "plural": plural,
                    }
                )
                return Engine().from_string(JS_CATALOG_TEMPLATE).render(context)

        return InlineCatalog().render_to_str()
