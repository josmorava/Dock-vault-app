"""Papelera (spec 04): lo borrado se guarda 30 días con `deleted_at` y luego se elimina para siempre.

`objects` (el gestor por defecto) solo ve lo que NO está en la papelera, así ninguna lista, búsqueda, aviso o
descarga puede mostrar algo borrado por descuido. `all_objects` lo ve todo (papelera, purga, borrado de cuentas).
"""

from django.db import models


class ActiveQuerySet(models.QuerySet):
    def trashed(self):
        return self.filter(deleted_at__isnull=False)


class ActiveManager(models.Manager.from_queryset(ActiveQuerySet)):
    def get_queryset(self):
        return super().get_queryset().filter(deleted_at__isnull=True)


class AllManager(models.Manager.from_queryset(ActiveQuerySet)):
    pass
