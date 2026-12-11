import uuid

from django.conf import settings
from django.db import models

from apps.core.trash_managers import ActiveManager, AllManager


class Note(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notes"
    )
    title = models.CharField(max_length=255)
    content = models.TextField(blank=True)
    due_date = models.DateField(null=True, blank=True)  # «Vence el»
    remind_at = models.DateTimeField(null=True, blank=True)  # «Recordarme el»
    # Estado de los avisos: se vacían al cambiar la fecha correspondiente (vuelven a avisar)
    reminder_sent_at = models.DateTimeField(null=True, blank=True)  # push del recordatorio enviado
    reminder_seen_at = models.DateTimeField(
        null=True, blank=True
    )  # «Entendido» en la página de avisos
    due_notified_at = models.DateTimeField(null=True, blank=True)  # push «por vencer» enviado
    # último aviso por correo enviado de la fecha (0 ninguno, 1 ≤30 días, 2 ≤7 días, 3 vencida); se vacía al cambiarla
    due_email_stage = models.PositiveSmallIntegerField(default=0)
    deleted_at = models.DateTimeField(null=True, blank=True)  # en la papelera desde
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ActiveManager()  # sin lo que está en la papelera
    all_objects = AllManager()  # todo (papelera y purga)

    class Meta:
        base_manager_name = "all_objects"
        ordering = ["-updated_at"]
        indexes = [
            models.Index(fields=["owner", "-updated_at"], name="note_owner_updated_idx"),
            models.Index(fields=["owner", "due_date"], name="note_owner_due_idx"),
            models.Index(fields=["owner", "remind_at"], name="note_owner_remind_idx"),
            models.Index(fields=["owner", "deleted_at"], name="note_owner_deleted_idx"),
        ]

    def __str__(self):
        return self.title
