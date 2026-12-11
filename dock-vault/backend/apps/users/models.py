import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _


class User(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=150, blank=True)
    is_admin = models.BooleanField(default=False)
    session_timeout_minutes = models.PositiveIntegerField(default=30)
    dark_mode_preference = models.CharField(
        max_length=10,
        choices=[("system", _("System")), ("light", _("Light")), ("dark", _("Dark"))],
        default="system",
    )
    language = models.CharField(
        max_length=10,
        choices=[("es", "Español"), ("en-us", "English")],
        default="es",
    )

    # Correo confirmado. Vale `True` por defecto (cuentas creadas por el administrador y anteriores al registro
    # abierto); el registro propio lo crea en `False` hasta que se abre el enlace del correo.
    email_verified = models.BooleanField(default=True)
    pending_email = models.EmailField(blank=True)  # correo nuevo a la espera de su confirmación
    terms_version = models.CharField(max_length=20, blank=True)  # versión de los términos aceptada
    terms_accepted_at = models.DateTimeField(null=True, blank=True)
    deletion_scheduled_at = models.DateTimeField(
        null=True, blank=True
    )  # cuándo se borrará la cuenta
    notify_new_device = models.BooleanField(
        default=True
    )  # avisar por correo al entrar desde un dispositivo nuevo
    notify_expiry_email = models.BooleanField(
        default=True
    )  # avisar por correo de documentos y notas por vencer o vencidos

    # Verificación en dos pasos (código de una app de autenticación). El secreto se guarda cifrado.
    totp_secret = models.CharField(max_length=255, blank=True)
    totp_enabled = models.BooleanField(default=False)
    totp_enabled_at = models.DateTimeField(null=True, blank=True)
    totp_last_step = models.BigIntegerField(
        default=0
    )  # último intervalo aceptado: un código no vale dos veces

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    def __str__(self):
        return self.email


class PushSubscription(models.Model):
    """Un navegador o teléfono que aceptó recibir avisos (Web Push). Se borra si el servicio responde 404/410."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="push_subscriptions")
    endpoint = models.URLField(max_length=1000, unique=True)
    p256dh = models.CharField(max_length=255)
    auth = models.CharField(max_length=255)
    user_agent = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.owner} · {self.user_agent[:40]}"


class Activity(models.Model):
    """Historial de actividad de una cuenta: qué se hizo, sobre qué, desde qué dispositivo y cuándo.

    Se guarda solo lo que la persona necesita para revisar su cuenta (nunca contraseñas ni contenido de archivos)
    y se borra a los `ACTIVITY_RETENTION_DAYS` días (`manage.py purge_trash`).
    """

    id = models.BigAutoField(primary_key=True)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="activity")
    action = models.CharField(max_length=40)  # código estable; el texto se traduce al mostrarlo
    target_kind = models.CharField(max_length=20, blank=True)  # document | note | user
    target_id = models.UUIDField(null=True, blank=True)
    target_name = models.CharField(max_length=255, blank=True)
    device = models.CharField(max_length=120, blank=True)  # «Chrome · macOS» (del user agent)
    ip = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["owner", "-created_at"], name="activity_owner_created_idx")]


class UserSession(models.Model):
    """Un dispositivo con la sesión iniciada: enlaza la sesión de Django con su dueño para poder
    listarlas en Ajustes y cerrarlas a distancia."""

    session_key = models.CharField(max_length=40, unique=True)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="devices")
    user_agent = models.CharField(max_length=300, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-last_seen"]


class TrustedDevice(models.Model):
    """Un navegador reconocido: lleva una cookie firmada con `device_id`. Sirve para avisar por correo cuando se
    entra desde uno que no se había visto (y para que «No fui yo» lo marque como no confiable)."""

    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="known_devices")
    device_id = models.UUIDField(default=uuid.uuid4)
    user_agent = models.CharField(max_length=300, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    trusted = models.BooleanField(default=True)
    first_seen = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["owner", "device_id"], name="trusted_device_unique")
        ]


class RecoveryCode(models.Model):
    """Código de respaldo de un solo uso para entrar si no se tiene la app de autenticación. Solo se guarda su huella."""

    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="recovery_codes")
    digest = models.CharField(max_length=64)
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["owner", "digest"], name="recovery_code_unique")
        ]
