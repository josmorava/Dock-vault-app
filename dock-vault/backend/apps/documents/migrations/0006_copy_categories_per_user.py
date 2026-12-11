from django.conf import settings
from django.db import migrations


def copy_base_categories(apps, schema_editor):
    """Cada usuario recibe su copia de las categorías base (bloqueadas) y sus documentos pasan a ella.
    Después se borran las globales, que ya no las usa nadie."""
    category = apps.get_model("documents", "Category")
    document = apps.get_model("documents", "Document")
    user_model = apps.get_model(settings.AUTH_USER_MODEL)
    bases = list(category.objects.filter(owner__isnull=True, code__isnull=False))
    for user in user_model.objects.all():
        taken = {name.casefold() for name in category.objects.filter(owner=user).values_list("name", flat=True)}
        for base in bases:
            name = base.name
            if name.casefold() in taken:  # ya tenía una propia con ese nombre: la copia lleva un sufijo
                name = f"{base.name} ({base.code})"
            copy = category.objects.create(
                owner=user, code=base.code, name=name, color=base.color, is_locked=True, is_default=True
            )
            taken.add(name.casefold())
            document.objects.filter(owner=user, category=base).update(category=copy)
    for base in bases:
        base.delete()  # si quedara algún documento apuntando a la global, esto fallaría en voz alta


class Migration(migrations.Migration):
    """Paso 2: copia las categorías base a cada usuario existente (los nuevos las reciben al crearse)."""

    dependencies = [("documents", "0005_category_per_user")]

    operations = [migrations.RunPython(copy_base_categories, migrations.RunPython.noop)]
