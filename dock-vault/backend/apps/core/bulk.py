"""Selección múltiple (spec 04): leer la lista de elementos que manda la interfaz."""

import json
import uuid

MAX_BULK = 200  # tope por petición: la lista carga de 15 en 15 y la papelera muestra 200


def _uuid(value):
    try:
        return uuid.UUID(str(value))
    except (ValueError, AttributeError, TypeError):
        return None


def read_json(request):
    try:
        data = json.loads(request.body or b"{}")
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def read_ids(values):
    """Los UUID válidos de la lista, sin repetir y como mucho `MAX_BULK` (lo demás se ignora)."""
    ids = []
    for value in values if isinstance(values, list) else []:
        parsed = _uuid(value)
        if parsed is not None and parsed not in ids:
            ids.append(parsed)
    return ids[:MAX_BULK]
