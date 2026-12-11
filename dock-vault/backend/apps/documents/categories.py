"""Categorías base de DocVault: la plantilla que se copia a cada usuario al crear su cuenta.

Cada una tiene un `code` estable y su nombre en inglés como msgid (se traduce al mostrarse con los
.po de esta app). El color es el relleno pastel del sticker (ver .docs/04-UIUX-Design-Brief.md §2).
"""

from django.utils.translation import gettext_noop

DEFAULT_CATEGORIES = [
    ("identity", gettext_noop("Identity"), "#C7CCFF"),
    ("education", gettext_noop("Education"), "#A8EDEA"),
    ("health", gettext_noop("Health"), "#FFC2BF"),
    ("legal", gettext_noop("Legal"), "#FFE0A3"),
    ("finance", gettext_noop("Finance"), "#B5F0CD"),
    ("vehicles", gettext_noop("Vehicles"), "#BBD9FF"),
    ("housing", gettext_noop("Housing"), "#DCCBFF"),
    ("other", gettext_noop("Other"), "#DADDE0"),
]

# Colores que puede elegir una categoría propia (los mismos pasteles de los stickers)
STICKER_COLORS = [color for _code, _name, color in DEFAULT_CATEGORIES]
DEFAULT_COLOR = "#DADDE0"


BASE_NAMES = {code: name for code, name, _color in DEFAULT_CATEGORIES}


def ensure_user_categories(user, category_model, codes=None):
    """Da a `user` las categorías base que le falten (comparando por `code`). Se puede ejecutar varias veces.

    Cada persona tiene SUS categorías: las 8 base son la plantilla que se copia al crear la cuenta (bloqueadas, para
    que no se borren por descuido). Si la persona ya tiene una categoría con ese nombre, esa se respeta y no se
    duplica. `codes` limita cuáles se crean (restaurar solo algunas). Devuelve cuántas se crearon.
    """
    from django.utils.translation import gettext

    existing = list(category_model.objects.filter(owner=user).values_list("code", "name"))
    have_codes = {code for code, _name in existing if code}
    taken = {name.casefold() for _code, name in existing}
    new = []
    for code, msgid, color in DEFAULT_CATEGORIES:
        if codes is not None and code not in codes:
            continue
        if code in have_codes or {msgid.casefold(), gettext(msgid).casefold()} & taken:
            continue
        new.append(category_model(owner=user, code=code, name=msgid, color=color, is_locked=True))
    category_model.objects.bulk_create(new)
    return len(new)
