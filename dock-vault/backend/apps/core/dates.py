"""Fechas de vencimiento compartidas por Documentos y Notas.

«Por vencer» = vence en 30 días o menos; «vencido» = la fecha ya pasó. «Hoy» es la fecha de la app
(`TIME_ZONE`, America/Panama), no la del servidor (el contenedor va en UTC y de noche adelantaría el día).
"""

from datetime import timedelta

from django.utils import timezone

SOON_DAYS = 30


def today():
    return timezone.localdate()


def soon_limit():
    """Último día que todavía cuenta como «por vencer»."""
    return today() + timedelta(days=SOON_DAYS)


def expiry_status(expiration_date):
    """'expired' si ya venció, 'soon' si vence en ≤ 30 días, None en otro caso."""
    if not expiration_date:
        return None
    days = (expiration_date - today()).days
    if days < 0:
        return "expired"
    return "soon" if days <= SOON_DAYS else None
