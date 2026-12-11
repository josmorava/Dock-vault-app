import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower
from django.utils.translation import gettext

from apps.core.trash_managers import ActiveManager, AllManager

from .categories import BASE_NAMES, DEFAULT_COLOR


class Category(models.Model):
    """Categoría de documentos. Cada usuario tiene las suyas: al crear la cuenta se le copian las 8 base (con su
    `code`) y desde Ajustes puede renombrarlas, cambiarles el color, bloquearlas o eliminarlas."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.SlugField(
        max_length=40, null=True, blank=True
    )  # solo las que vienen de las 8 base
    name = models.CharField(
        max_length=80
    )  # base sin renombrar: msgid en inglés (se traduce al mostrarse) · si no: el texto del usuario
    color = models.CharField(max_length=7, default=DEFAULT_COLOR)  # relleno pastel del sticker
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="categories"
    )
    is_locked = models.BooleanField(default=False)  # bloqueada: no se puede eliminar
    is_pinned = models.BooleanField(default=False)  # atajo fijado en el menú lateral

    class Meta:
        verbose_name_plural = "categories"
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "code"],
                condition=Q(code__isnull=False),
                name="uniq_category_code_per_owner",
            ),
            models.UniqueConstraint(
                Lower("name"),
                "owner",
                condition=Q(owner__isnull=False),
                name="uniq_category_name_per_owner",
            ),
        ]

    @property
    def display_name(self):
        """Una categoría base sin renombrar se traduce con los .po; si la persona la renombró (o es propia) se
        muestra tal cual."""
        return (
            gettext(self.name)
            if self.code and self.name == BASE_NAMES.get(self.code)
            else self.name
        )

    def __str__(self):
        return self.name


class Tag(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=50)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tags"
    )
    is_pinned = models.BooleanField(default=False)  # atajo fijado en el menú lateral

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("name"), "owner", name="uniq_tag_name_per_owner"),
        ]

    def __str__(self):
        return self.name


def document_upload_path(instance, filename):
    return f"{instance.owner_id}/{instance.id}/{filename}"


def thumbnail_upload_path(instance, filename):
    return f"{instance.owner_id}/{instance.id}/{filename}"


def preview_upload_path(instance, filename):
    return f"{instance.owner_id}/{instance.id}/{filename}"


class Document(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="documents"
    )
    name = models.CharField(max_length=255)
    original_filename = models.CharField(max_length=255, blank=True)
    file = models.FileField(upload_to=document_upload_path, max_length=500)
    thumbnail = models.FileField(
        upload_to=thumbnail_upload_path, max_length=500, null=True, blank=True
    )
    preview = models.FileField(upload_to=preview_upload_path, max_length=500, null=True, blank=True)
    # Reverso opcional de una foto (cédula, licencia…): JPEG normalizado (sin EXIF, HEIC convertido)
    back = models.FileField(upload_to=preview_upload_path, max_length=500, null=True, blank=True)
    file_type = models.CharField(max_length=100, blank=True)  # MIME real (magic bytes)
    file_size = models.PositiveIntegerField(default=0)
    sha256 = models.CharField(max_length=64, blank=True)
    # RESTRICT (no PROTECT): no deja borrar una categoría con documentos, pero sí al borrar a la persona, que se
    # lleva por delante sus categorías y sus documentos a la vez
    category = models.ForeignKey(Category, on_delete=models.RESTRICT, related_name="documents")
    tags = models.ManyToManyField(Tag, blank=True, related_name="documents")
    note = models.TextField(blank=True)
    expiration_date = models.DateField(null=True, blank=True)
    # cuándo se envió el push «por vencer»; se vacía al cambiar la fecha (vuelve a avisar)
    expiry_notified_at = models.DateTimeField(null=True, blank=True)
    # último aviso por correo enviado (0 ninguno, 1 ≤30 días, 2 ≤7 días, 3 vencido); se vacía al cambiar la fecha
    expiry_email_stage = models.PositiveSmallIntegerField(default=0)
    is_favorite = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)  # en la papelera desde
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ActiveManager()  # sin lo que está en la papelera
    all_objects = AllManager()  # todo (papelera y purga)

    class Meta:
        base_manager_name = "all_objects"
        indexes = [
            models.Index(fields=["owner", "category"]),
            models.Index(fields=["owner", "created_at"]),
            models.Index(fields=["owner", "expiration_date"]),
            models.Index(fields=["owner", "is_favorite"]),
            models.Index(fields=["owner", "sha256"]),
            models.Index(fields=["owner", "deleted_at"]),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return self.name


class ShareLink(models.Model):
    """Enlace temporal para que alguien sin cuenta descargue UN documento. El token (la «llave» del enlace) nunca se
    guarda: solo su huella, así que ni una filtración de la base permite reconstruir la URL."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="shares")
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="shares"
    )
    token_hash = models.CharField(max_length=64, unique=True)
    password_hash = models.CharField(max_length=255, blank=True)
    expires_at = models.DateTimeField()
    max_downloads = models.PositiveIntegerField(null=True, blank=True)  # nulo = sin límite
    downloads = models.PositiveIntegerField(default=0)
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
