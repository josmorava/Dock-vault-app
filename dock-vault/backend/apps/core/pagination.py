"""Paginación «Cargar más» compartida por Documentos y Notas.

«Cargar más» pide la página siguiente como recarga parcial de Inertia y el navegador la AÑADE a la lista
(`merge`); además escribe `?page=N` en la URL. Una carga completa con `?page=N` (recargar, «Volver a
Documentos», volver tras guardar una nota) devuelve de una vez las N primeras páginas, así la lista vuelve tal
como estaba (spec 02 R2). Como máximo `MAX_PAGES` de golpe.
"""

MAX_PAGES = 10


def page_number(request):
    """La página pedida (1 si falta o no es un número válido)."""
    try:
        return max(int(request.GET.get("page", 1)), 1)
    except ValueError:
        return 1


def page_window(request, size):
    """(página, desde, hasta) para cortar la consulta: una página en «Cargar más»; las N primeras al cargar
    la página entera."""
    page = page_number(request)
    if "X-Inertia-Partial-Data" in request.headers:
        return page, (page - 1) * size, page * size
    page = min(page, MAX_PAGES)
    return page, 0, page * size
