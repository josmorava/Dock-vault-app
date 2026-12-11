"""Capa fina sobre el adaptador oficial de Inertia (`inertia-django` 2.x).

Mantiene la API que usa Corpus App (`render_inertia`, `share_flash`) pero con un flash de un solo uso:
`share_flash()` guarda mensajes y errores en la sesión y la SIGUIENTE página renderizada los recibe
como las props `flash` y `errors`; después desaparecen solos (no hace falta limpiar nada a mano).
"""

from inertia import render as _inertia_render

FLASH_SESSION_KEY = "dv_flash"
EMPTY_FLASH = {"success": False, "error": False, "undo": False}


def share_flash(request, success=False, error=False, errors=None, undo=None):
    """Prepara el mensaje (texto o False) y los errores por campo para la próxima página. `undo` (opcional):
    `{"items": [{"kind", "id"}]}` con lo que «Deshacer» debe restaurar de la papelera (el aviso muestra el botón)."""
    request.session[FLASH_SESSION_KEY] = {
        "flash": {"success": success or False, "error": error or False, "undo": undo or False},
        "errors": errors or {},
    }


def render_inertia(request, component_name, props=None):
    merged = dict(props or {})
    # Los manejadores de error (400/403/404/500) pueden ejecutarse sin sesión (p. ej. Host inválido):
    # no se rompe, simplemente no hay flash.
    session = getattr(request, "session", None)
    stored = session.pop(FLASH_SESSION_KEY, None) if session is not None else None
    merged["flash"] = stored["flash"] if stored else dict(EMPTY_FLASH)
    merged["errors"] = stored["errors"] if stored else {}
    return _inertia_render(request, component_name, props=merged)
