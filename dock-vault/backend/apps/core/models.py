from django.db import models


class SiteSettings(models.Model):
    """Ajustes de todo el sitio que el administrador cambia desde la app (una sola fila, `pk=1`)."""

    signup_paused = models.BooleanField(
        default=False,
        help_text="Pausa el registro de cuentas nuevas aunque la configuración del servidor lo permita.",
    )

    class Meta:
        verbose_name_plural = "site settings"

    @classmethod
    def load(cls) -> "SiteSettings":
        row, _created = cls.objects.get_or_create(pk=1)
        return row
