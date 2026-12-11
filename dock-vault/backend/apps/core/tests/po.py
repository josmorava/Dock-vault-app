"""Lector mínimo de archivos .po para las pruebas de traducciones (sin dependencias extra)."""

import re
from dataclasses import dataclass, field
from pathlib import Path

QUOTED = re.compile(r'"((?:[^"\\]|\\.)*)"')


@dataclass
class Entry:
    msgid: str = ""
    msgid_plural: str = ""
    msgstr: list = field(default_factory=list)
    fuzzy: bool = False
    line: int = 0

    @property
    def translated(self) -> bool:
        return bool(self.msgstr) and all(text.strip() for text in self.msgstr)


def _unquote(raw: str) -> str:
    return "".join(
        part.replace('\\"', '"').replace("\\n", "\n").replace("\\\\", "\\")
        for part in QUOTED.findall(raw)
    )


def read_po(path: Path) -> list[Entry]:
    """Entradas vigentes del .po (sin la cabecera ni las obsoletas `#~`)."""
    entries, current, target = [], None, None
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if line.startswith("#~"):
            continue
        if line.startswith("#,"):
            if current is None or current.msgid or current.msgstr:
                current = Entry(line=number)
                entries.append(current)
            current.fuzzy = current.fuzzy or "fuzzy" in line
            continue
        if line.startswith("msgid_plural "):
            current.msgid_plural, target = _unquote(line[len("msgid_plural ") :]), "plural"
        elif line.startswith("msgid "):
            if current is None or current.msgid or current.msgstr:
                current = Entry(line=number)
                entries.append(current)
            current.msgid, target = _unquote(line[len("msgid ") :]), "id"
        elif line.startswith("msgstr["):
            current.msgstr.append(_unquote(line.split("]", 1)[1]))
            target = "str"
        elif line.startswith("msgstr "):
            current.msgstr.append(_unquote(line[len("msgstr ") :]))
            target = "str"
        elif line.startswith('"') and target:
            text = _unquote(line)
            if target == "id":
                current.msgid += text
            elif target == "plural":
                current.msgid_plural += text
            else:
                current.msgstr[-1] += text
    return [e for e in entries if e.msgid]  # la cabecera tiene msgid vacío
