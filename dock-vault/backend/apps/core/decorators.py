import json
from functools import wraps

from django.http import JsonResponse
from django.utils.translation import gettext as _


def json_format_required(func):
    """Las peticiones POST/PUT/PATCH deben traer un cuerpo JSON válido (Inertia lo envía así)."""

    @wraps(func)
    def wrapper(request, *args, **kwargs):
        if request.method in ("POST", "PUT", "PATCH") and not request.content_type.startswith(
            "multipart/"
        ):
            try:
                json.loads(request.body or b"{}")
            except json.JSONDecodeError:
                return JsonResponse(
                    {"error": True, "message": _("A valid JSON body is required.")}, status=400
                )
        return func(request, *args, **kwargs)

    return wrapper


def admin_required(func):
    """Solo administradores (is_admin o superusuario); a los demás se les responde 403."""
    from django.core.exceptions import PermissionDenied

    @wraps(func)
    def wrapper(request, *args, **kwargs):
        user = request.user
        if not (user.is_authenticated and (user.is_admin or user.is_superuser)):
            raise PermissionDenied
        return func(request, *args, **kwargs)

    return wrapper
