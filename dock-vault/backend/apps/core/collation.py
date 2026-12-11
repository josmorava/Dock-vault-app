"""Orden alfabético en español (spec 02 R10).

La intercalación por defecto de Postgres ordena por bytes («Cédula» tras «Contrato», «Álvaro» tras «Zeta»).
La ICU `es-x-icu` ignora mayúsculas y tildes y pone la «ñ» después de la «n», como en el diccionario.
Viene con Postgres 16 (también en Neon, Supabase y la imagen alpine).
"""

from django.db.models.functions import Collate, Lower

SPANISH = "es-x-icu"


def spanish_order(field):
    return Collate(Lower(field), SPANISH)
