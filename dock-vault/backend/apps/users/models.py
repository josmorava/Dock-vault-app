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
    """Historial de actividad de una cuenta (spec 04): qué se hizo, sobre qué, desde qué dispositivo y cuándo.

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
    """Un dispositivo con la sesión iniciada (spec 04): enlaza la sesión de Django con su dueño para poder
    listarlas en Ajustes y cerrarlas a distancia."""

    session_key = models.CharField(max_length=40, unique=True)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="devices")
    user_agent = models.CharField(max_length=300, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-last_seen"]
