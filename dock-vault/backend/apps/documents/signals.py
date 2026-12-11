from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .categories import ensure_user_categories
from .models import Category


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def give_new_accounts_their_categories(sender, instance, created, raw=False, **kwargs):
    """Toda cuenta nueva (Ajustes, `createsuperuser`, el panel de administración, pruebas…) recibe sus categorías."""
    if created and not raw:
        ensure_user_categories(instance, Category)
