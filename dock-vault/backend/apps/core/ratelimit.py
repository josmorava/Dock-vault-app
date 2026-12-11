"""Contador de intentos por ventana de tiempo, sobre la caché compartida entre procesos."""

from django.core.cache import cache


def hit(key: str, limit: int, window: int) -> bool:
    """Cuenta un intento; `True` si todavía está dentro del límite de la ventana (en segundos)."""
    cache.add(key, 0, window)
    try:
        return cache.incr(key) <= limit
    except ValueError:  # la clave caducó justo ahora
        cache.set(key, 1, window)
        return True
