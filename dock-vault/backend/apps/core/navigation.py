"""Volver a la página de la que vino la petición (spec 02 R14 · spec 03 §3.1)."""

from urllib.parse import urlsplit

from django.utils.http import url_has_allowed_host_and_scheme


def back_to(request, fallback, same_page=False):
    """El Referer si es de este sitio (y, con `same_page`, de la misma página que `fallback`, p. ej. para
    conservar `?tab=` en Ajustes); si no, `fallback`."""
    referer = request.headers.get("Referer", "")
    if not referer or not url_has_allowed_host_and_scheme(referer, {request.get_host()}):
        return fallback
    if same_page and urlsplit(referer).path != urlsplit(fallback).path:
        return fallback
    return referer
