"""Validación de los formularios de usuarios con Marshmallow (mismo patrón que Corpus App)."""

from django.conf import settings
from django.utils.translation import gettext_noop
from marshmallow import ValidationError, fields, validate, validates_schema

from apps.core.schemas import REQUIRED, BaseSchema, email, text

LANGUAGE_CODES = [code for code, _name in settings.LANGUAGES]
THEMES = ["system", "light", "dark"]
MIN_TIMEOUT, MAX_TIMEOUT = 5, 480


def _not_blank(value):
    if not value.strip():
        raise ValidationError(REQUIRED)


def person_name(**kwargs):
    """Nombre de la persona: obligatorio (sale en los correos: «Hola, Ana,»), sin solo espacios, 150 como máximo."""
    return text(
        validate=[
            validate.Length(max=150, error=gettext_noop("Too long (150 characters max).")),
            _not_blank,
        ],
        **kwargs,
    )


class LoginSchema(BaseSchema):
    email = email(required=True)
    password = text(required=True)


class TwoFactorCodeSchema(BaseSchema):
    code = text(required=True)


class TwoFactorChallengeSchema(BaseSchema):
    code = text(required=True)
    remember = fields.Bool(load_default=False)


class TwoFactorDisableSchema(BaseSchema):
    password = text(required=True)
    code = text(required=True)


class TwoFactorPasswordSchema(BaseSchema):
    password = text(required=True)


class RegisterSchema(BaseSchema):
    name = person_name(required=True)
    email = email(required=True)
    password = text(required=True)
    accept_terms = fields.Bool(load_default=False)
    website = fields.Str(load_default="")  # campo trampa para robots
    turnstile = fields.Str(load_default="")


class SignupPauseSchema(BaseSchema):
    paused = fields.Bool(required=True)


class ProfileSchema(BaseSchema):
    name = person_name(required=True)
    language = fields.Str(load_default=None, validate=validate.OneOf(LANGUAGE_CODES))
    theme = fields.Str(load_default=None, validate=validate.OneOf(THEMES))


class EmailChangeSchema(BaseSchema):
    email = email(required=True)
    current_password = text(required=True)


class PasswordChangeSchema(BaseSchema):
    current_password = text(required=True)
    new_password = text(required=True)
    new_password_confirmation = text(required=True)

    @validates_schema
    def passwords_match(self, data, **kwargs):
        if data.get("new_password") != data.get("new_password_confirmation"):
            raise ValidationError(
                gettext_noop("The new passwords do not match."), "new_password_confirmation"
            )


class ForgotPasswordSchema(BaseSchema):
    email = email(required=True)
    website = fields.Str(load_default="")
    turnstile = fields.Str(load_default="")


class AlertsSchema(BaseSchema):
    notify_new_device = fields.Bool()
    notify_expiry_email = fields.Bool()


class DeleteAccountSchema(BaseSchema):
    password = text(required=True)


class ResetPasswordSchema(BaseSchema):
    new_password = text(required=True)
    new_password_confirmation = text(required=True)

    @validates_schema
    def passwords_match(self, data, **kwargs):
        if data.get("new_password") != data.get("new_password_confirmation"):
            raise ValidationError(
                gettext_noop("The new passwords do not match."), "new_password_confirmation"
            )


class SessionTimeoutSchema(BaseSchema):
    session_timeout_minutes = fields.Int(
        required=True,
        validate=validate.Range(
            min=MIN_TIMEOUT,
            max=MAX_TIMEOUT,
            error=gettext_noop("Choose between 5 and 480 minutes."),
        ),
        error_messages={"required": REQUIRED, "invalid": gettext_noop("Enter a number.")},
    )


class UserCreateSchema(BaseSchema):
    name = person_name(required=True)
    email = email(required=True)
    password = text(required=True)
