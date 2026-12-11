"""Extrae los textos nuevos a los .po de cada app.

· Backend (Python y plantillas): `apps/<app>/locale/<idioma>/LC_MESSAGES/django.po`, con `makemessages`
  ejecutado dentro de la carpeta de cada app.
· Frontend (.vue/.ts): `djangojs.po` de la app a la que pertenece cada archivo (FRONTEND_RULES). Como los
  .vue viven en `frontend/src` y no dentro de cada app, se copian a una carpeta temporal por app y se
  extraen desde ahí; las traducciones ya hechas se conservan (makemessages las fusiona).

Los comentarios `#:` de los .po llevan solo el archivo (sin número de línea, como en Legalys): así un cambio
de código no ensucia los .po con líneas movidas.

Uso: manage.py extract_translations [--lang es] [--app users --app core] [--skip-js] [--skip-py]
Los textos van como cadenas literales: $_("Save"), _("Save"), $n_("%s doc", "%s docs", n); también dentro
de atributos (:label="$_('Email')"). Nunca con acentos graves (`texto`) ni concatenados.
"""

import os
import re
import shutil
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.test.utils import override_settings

# (prefijo dentro de frontend/src, app). Gana la primera regla que coincida; el resto va a `core`.
FRONTEND_RULES = [
    ("Pages/Auth/", "users"),
    ("Pages/Settings/", "users"),
    ("Pages/Documents/", "documents"),
    ("Components/Documents/", "documents"),
    ("Pages/Notes/", "notes"),
    ("Components/Notes/", "notes"),
]
DEFAULT_APP = "core"
PLURAL_FORMS = {"es": "nplurals=2; plural=(n != 1);", "en": "nplurals=2; plural=(n != 1);"}
JS_SUFFIXES = {".vue", ".ts", ".js"}


# Llamadas de traducción en archivos .vue/.ts. xgettext no entiende las plantillas HTML (un atributo como
# :label="$_('Email')" lo lee como una cadena JS y se lo salta), así que los textos se buscan con una
# expresión regular y se pasan a un archivo JS mínimo que conserva el número de línea original.
LITERAL = r"""(?:"((?:[^"\\]|\\.)*)"|'((?:[^'\\]|\\.)*)')"""
CALL = re.compile(
    r"(?<![\w$])(?:window\.)?(?P<fn>\$n_|n_|ngettext|\$_|_|gettext)\(\s*"
    + LITERAL
    + r"(?:\s*,\s*"
    + LITERAL
    + r")?"
)
SKIP_FILES = {"gettext.ts"}  # define las funciones y trae ejemplos en comentarios


def _js_literal(double_quoted, single_quoted):
    text = (
        double_quoted
        if double_quoted is not None
        else single_quoted.replace("\\'", "'").replace('"', '\\"')
    )
    return f'"{text}"'


def to_js_stub(source: str) -> str:
    """Devuelve un JS con solo las llamadas gettext/ngettext, cada una en su línea original."""
    lines = []
    for line in source.splitlines():
        calls = []
        for match in CALL.finditer(line):
            first = _js_literal(match.group(2), match.group(3))
            if match.group("fn") in ("$n_", "n_", "ngettext") and (
                match.group(4) is not None or match.group(5) is not None
            ):
                second = _js_literal(match.group(4), match.group(5))
                calls.append(f"ngettext({first}, {second}, 0);")
            else:
                calls.append(f"gettext({first});")
        lines.append(" ".join(calls))
    return "\n".join(lines) + "\n"


def normalize_header(po_path: Path, lang: str) -> None:
    """Cabecera limpia del .po (makemessages deja marcadores de plantilla y un plural erróneo para es)."""
    text = po_path.read_text(encoding="utf-8")
    text = text.replace("# SOME DESCRIPTIVE TITLE.", "# DocVault — traducciones.")
    text = text.replace("# Copyright (C) YEAR THE PACKAGE'S COPYRIGHT HOLDER\n", "")
    text = text.replace(
        "# This file is distributed under the same license as the PACKAGE package.\n", ""
    )
    text = text.replace("# FIRST AUTHOR <EMAIL@ADDRESS>, YEAR.\n", "")
    text = text.replace('#, fuzzy\nmsgid ""', 'msgid ""', 1)
    text = text.replace("Project-Id-Version: PACKAGE VERSION", "Project-Id-Version: DocVault")
    text = text.replace("Last-Translator: FULL NAME <EMAIL@ADDRESS>", "Last-Translator: DocVault")
    text = text.replace("Language-Team: LANGUAGE <LL@li.org>", f"Language-Team: {lang}")
    text = text.replace(
        "PO-Revision-Date: YEAR-MO-DA HO:MI+ZONE", "PO-Revision-Date: 2026-01-01 00:00+0000"
    )
    text = re.sub(r'"Language: [^\\]*\\n"', lambda _m: f'"Language: {lang}\\n"', text, count=1)
    if lang in PLURAL_FORMS:
        text = re.sub(
            r'"Plural-Forms:(?:[^"\\]|\\.)*"\n(?:"(?:[^"\\]|\\.)*"\n)*?(?=\n|#|msgid)',
            lambda _m: f'"Plural-Forms: {PLURAL_FORMS[lang]}\\n"\n',
            text,
            count=1,
        )
    po_path.write_text(text, encoding="utf-8")


def app_for(rel_path: str) -> str:
    for prefix, app in FRONTEND_RULES:
        if rel_path.startswith(prefix):
            return app
    return DEFAULT_APP


class Command(BaseCommand):
    help = "Extrae los textos nuevos a los .po de cada app (django.po y djangojs.po)"

    def add_arguments(self, parser):
        parser.add_argument("--lang", default="es")
        parser.add_argument("--app", action="append", dest="apps")
        parser.add_argument("--skip-js", action="store_true")
        parser.add_argument("--skip-py", action="store_true")

    def handle(self, *args, **options):
        lang = options["lang"]
        apps = options["apps"] or settings.APP_LOCALES
        for app in apps:
            if not options["skip_py"]:
                self.extract_django(app, lang)
            if not options["skip_js"]:
                self.extract_js(app, lang)

    # ── backend ───────────────────────────────────────────────────────────────────────────
    def extract_django(self, app, lang):
        app_dir = settings.BASE_DIR / "apps" / app
        (app_dir / "locale" / lang / "LC_MESSAGES").mkdir(parents=True, exist_ok=True)
        cwd = os.getcwd()
        os.chdir(app_dir)
        try:
            # Sin LOCALE_PATHS: si no, makemessages escribiría todo en la carpeta global `locale/`
            with override_settings(LOCALE_PATHS=[]):
                call_command(
                    "makemessages",
                    locale=[lang],
                    domain="django",
                    ignore_patterns=["tests/*", "migrations/*", "locale/*", "management/*"],
                    add_location="file",
                    verbosity=0,
                )
        finally:
            os.chdir(cwd)
        po_path = app_dir / "locale" / lang / "LC_MESSAGES" / "django.po"
        if po_path.exists():
            normalize_header(po_path, lang)
            self.stdout.write(f"  {app}: django.po actualizado")
        else:
            self.stdout.write(f"  {app}: sin textos de backend")

    # ── frontend ──────────────────────────────────────────────────────────────────────────
    def frontend_files(self, app):
        src = Path(settings.FRONTEND_SRC_DIR)
        found = []
        for path in sorted(src.rglob("*")):
            if (
                path.suffix not in JS_SUFFIXES
                or path.name in SKIP_FILES
                or path.name.endswith((".d.ts", ".test.ts"))
            ):
                continue
            rel = path.relative_to(src).as_posix()
            if app_for(rel) == app:
                found.append(rel)
        return found

    def extract_js(self, app, lang):
        files = self.frontend_files(app)
        if not files:
            self.stdout.write(f"  {app}: sin archivos de frontend")
            return
        target = settings.BASE_DIR / "apps" / app / "locale" / lang / "LC_MESSAGES" / "djangojs.po"
        src = Path(settings.FRONTEND_SRC_DIR)
        cwd = os.getcwd()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for rel in files:
                dest = tmp / "frontend" / "src" / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(
                    to_js_stub((src / rel).read_text(encoding="utf-8")), encoding="utf-8"
                )
            po_dir = tmp / "locale" / lang / "LC_MESSAGES"
            po_dir.mkdir(parents=True)
            if target.exists():
                shutil.copy(target, po_dir / "djangojs.po")  # conserva lo ya traducido
            os.chdir(tmp)
            try:
                with override_settings(LOCALE_PATHS=[]):
                    call_command(
                        "makemessages",
                        locale=[lang],
                        domain="djangojs",
                        extensions=["vue", "ts", "js"],
                        add_location="file",
                        verbosity=0,
                    )
            finally:
                os.chdir(cwd)
            result = po_dir / "djangojs.po"
            if result.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(result, target)
                normalize_header(target, lang)
                self.stdout.write(f"  {app}: djangojs.po actualizado ({len(files)} archivos)")
            else:
                self.stdout.write(f"  {app}: sin textos traducibles en el frontend")
