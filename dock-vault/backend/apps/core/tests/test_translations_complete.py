"""Guardia de traducciones: ningún texto visible queda sin extraer ni sin traducir al español.

Complementa a `make messages`: si alguien añade un `_("…")` o un `$_("…")` y se olvida de extraerlo o de
traducirlo, estas pruebas fallan y dicen cuál es.
"""

import ast
from pathlib import Path

import pytest
from django.conf import settings

from apps.core.management.commands.extract_translations import CALL, SKIP_FILES

from .po import read_po

APPS = Path(settings.BASE_DIR) / "apps"
PO_FILES = sorted(APPS.glob("*/locale/es/LC_MESSAGES/*.po"))
# En el repo el frontend está junto al backend; en el contenedor se monta en /frontend/src
FRONTEND = next(
    (
        p
        for p in (Path(settings.BASE_DIR).parent / "frontend" / "src", Path("/frontend/src"))
        if p.exists()
    ),
    None,
)
PY_TRANSLATORS = {"_", "gettext", "gettext_lazy", "gettext_noop", "ngettext", "ngettext_lazy"}


def label(path: Path) -> str:
    return f"{path.parent.parent.parent.parent.name}/{path.name}"


def msgids(kind: str) -> set[str]:
    """Todos los textos conocidos de un tipo («django» o «djangojs») en el catálogo de todas las apps."""
    found = set()
    for path in PO_FILES:
        if path.stem == kind:
            for entry in read_po(path):
                found.add(entry.msgid)
    return found


def test_there_are_catalogs_to_check():
    assert {label(p) for p in PO_FILES} >= {
        "documents/django.po",
        "documents/djangojs.po",
        "core/djangojs.po",
    }


@pytest.mark.parametrize("path", PO_FILES, ids=label)
def test_no_entry_is_empty_or_fuzzy(path):
    problems = [
        f"línea {e.line}: {e.msgid[:70]!r} " + ("(aproximada)" if e.fuzzy else "(sin traducir)")
        for e in read_po(path)
        if e.fuzzy or not e.translated
    ]
    assert not problems, f"{label(path)} tiene entradas pendientes:\n" + "\n".join(problems)


def python_texts():
    """Textos literales pasados a gettext en el código Python de las apps (sin pruebas ni migraciones)."""
    for path in sorted(APPS.rglob("*.py")):
        parts = set(path.relative_to(APPS).parts)
        if parts & {"tests", "migrations", "locale"} or path.name in {"conftest.py"}:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not (isinstance(node, ast.Call) and node.args):
                continue
            func = node.func
            name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
            first = node.args[0]
            if (
                name in PY_TRANSLATORS
                and isinstance(first, ast.Constant)
                and isinstance(first.value, str)
            ):
                yield path.relative_to(APPS), node.lineno, first.value


def test_every_backend_text_is_in_a_catalog():
    known = msgids("django")
    missing = [f"{p}:{n}: {text[:70]!r}" for p, n, text in python_texts() if text not in known]
    assert not missing, "Textos del backend sin extraer (ejecuta `make messages`):\n" + "\n".join(
        missing
    )


def frontend_texts():
    for path in sorted(FRONTEND.rglob("*")):
        if (
            path.suffix not in {".vue", ".ts", ".js"}
            or path.name in SKIP_FILES
            or ".test." in path.name
        ):
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            for match in CALL.finditer(line):
                text = match.group(2) if match.group(2) is not None else match.group(3)
                yield path.relative_to(FRONTEND), number, text


@pytest.mark.skipif(FRONTEND is None, reason="no se encuentra la carpeta del frontend")
def test_every_frontend_text_is_in_a_catalog():
    known = msgids("djangojs")
    missing = []
    for path, number, text in frontend_texts():
        text = text.replace("\\'", "'").replace('\\"', '"')
        if text not in known:
            missing.append(f"{path}:{number}: {text[:70]!r}")
    assert not missing, "Textos del frontend sin extraer (ejecuta `make messages`):\n" + "\n".join(
        missing
    )


@pytest.mark.parametrize("path", PO_FILES, ids=label)
def test_po_locations_have_the_file_only_not_the_line_number(path):
    """Los comentarios `#:` llevan solo el archivo (como Legalys); con número de línea, cada cambio de código
    movería líneas en todos los .po."""
    with_line = [
        line
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.startswith("#: ")
        and any(part.rsplit(":", 1)[-1].isdigit() for part in line[3:].split())
    ]
    assert not with_line, f"{label(path)}: ejecuta `make messages` ({with_line[:2]})"


@pytest.mark.parametrize("path", PO_FILES, ids=label)
def test_po_header_has_the_two_form_plural_rule_and_a_blank_line_after(path):
    """`makemessages` deja para es un plural de 3 formas y, en un .po nuevo, sin línea en blanco tras la cabecera
    (la primera traducción quedaba fuera): el extractor los normaliza y esta prueba lo vigila."""
    text = path.read_text(encoding="utf-8")
    header, _, rest = text.partition('"Plural-Forms:')
    assert rest.startswith(' nplurals=2; plural=(n != 1);\\n"\n\n'), label(path)
