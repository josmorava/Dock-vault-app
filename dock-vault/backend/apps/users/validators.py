"""Validadores de contraseña propios (se suman a los de Django en `AUTH_PASSWORD_VALIDATORS`)."""

import re

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

MIN_LENGTH = 8
# Mismas reglas que la lista de requisitos que ve la persona al escribir (frontend `utils/password.ts`).
RULES = [
    ("length", gettext_lazy("at least 8 characters"), lambda p: len(p) >= MIN_LENGTH),
    ("digit", gettext_lazy("a number"), lambda p: re.search(r"\d", p) is not None),
    ("upper", gettext_lazy("an uppercase letter"), lambda p: any(c.isupper() for c in p)),
    ("lower", gettext_lazy("a lowercase letter"), lambda p: any(c.islower() for c in p)),
    (
        "special",
        gettext_lazy("a special character"),
        lambda p: re.search(r"[^\w\s]|_", p) is not None,
    ),
]


class PasswordComplexityValidator:
    """8 caracteres como mínimo, con número, mayúscula, minúscula y un carácter especial."""

    def validate(self, password, user=None):
        missing = [str(label) for _code, label, ok in RULES if not ok(password)]
        if missing:
            raise ValidationError(
                _("The password must contain %(rules)s.") % {"rules": ", ".join(missing)},
                code="password_too_simple",
            )

    def get_help_text(self):
        return _(
            "The password must have at least 8 characters, a number, an uppercase letter, "
            "a lowercase letter and a special character."
        )
