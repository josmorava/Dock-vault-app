from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from apps.documents.categories import ensure_user_categories
from apps.documents.models import Category


class Command(BaseCommand):
    help = (
        "Da a cada usuario las categorías base que le falten. Las cuentas nuevas las reciben solas; "
        "esto sirve para reparar cuentas antiguas. Se puede ejecutar varias veces."
    )

    def handle(self, *args, **options):
        users = get_user_model().objects.all()
        created = sum(ensure_user_categories(user, Category) for user in users)
        self.stdout.write(f"Usuarios revisados: {users.count()} · categorías creadas: {created}")
