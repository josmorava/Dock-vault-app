"""Seguridad de la cuenta por correo: confirmar el correo, cambiarlo con confirmación y avisar de dispositivos nuevos.

Los enlaces van firmados (`tokens`); cuando una acción debe valer una sola vez, el enlace lleva un dato que deja de
coincidir tras usarlo (el correo pendiente, el hash de la contraseña).
"""

import uuid

from django.conf import settings
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import ratelimit
from apps.core.logs import log_error, log_ok

from . import activity, devices, mailer, tokens
from .models import TrustedDevice, User


def _footer() -> str:
    return _("You received this email because of activity on a DocVault account with this address.")


def mask_email(email: str) -> str:
    """«j***@example.com»: lo justo para reconocerlo sin enseñarlo entero."""
    local, _sep, domain = email.partition("@")
    return f"{local[:1]}***@{domain}" if domain else email


def partial_ip(ip: str | None) -> str:
    """Oculta el último tramo de la IP (192.168.1.x); en IPv6 deja los primeros bloques."""
    if not ip:
        return ""
    if ":" in ip:
        return ":".join(ip.split(":")[:3]) + ":…"
    return ".".join(ip.split(".")[:3]) + ".x"


def _send(request, user, to, build):
    """Arma y envía un correo; un fallo de correo se anota pero nunca rompe la acción de la persona."""
    try:
        with mailer.in_language(user) as lang:
            kwargs = build(lang)
        mailer.send_notice(to=to, lang=lang, name=user.name, **kwargs)
    except Exception:  # SMTP caído, credenciales mal puestas…
        log_error("users", "email", user, "no se pudo enviar el correo")
        return False
    return True


# ── Confirmar el correo de una cuenta nueva ──────────────────────────────────────────────


def send_verification(request, user: User) -> bool:
    token = tokens.make("verify", {"uid": str(user.pk), "email": user.email})
    url = tokens.absolute(request, reverse("verify_email_confirm", args=[token]))

    def build(lang):
        return {
            "subject": _("Confirm your DocVault email"),
            "heading": _("Confirm your email"),
            "lines": [_("Welcome to DocVault. Confirm this address to start using your account.")],
            "button": _("Confirm my email"),
            "url": url,
            "notes": [
                _("The link expires in 24 hours."),
                _(
                    "If you did not create this account, ignore this message: it is deleted if it is not confirmed in 7 days."
                ),
            ],
            "footer": _footer(),
        }

    return _send(request, user, user.email, build)


def can_resend_verification(user: User) -> bool:
    return ratelimit.hit(f"verify:{user.pk}", settings.VERIFY_RESEND_MAX_PER_HOUR, 3600)


def confirm_verification(token: str) -> tuple[User | None, bool]:
    """La cuenta del enlace y si acaba de quedar confirmada (`False` si ya lo estaba)."""
    data = tokens.read("verify", token, settings.EMAIL_VERIFY_MAX_AGE)
    if not data:
        return None, False
    user = User.objects.filter(pk=data.get("uid"), email=data.get("email")).first()
    if user is None:
        return None, False
    changed = not user.email_verified
    if changed:
        user.email_verified = True
        user.save(update_fields=["email_verified"])
    return user, changed


def send_welcome(request, user: User) -> None:
    url = tokens.absolute(request, reverse("documents:index"))

    def build(lang):
        return {
            "subject": _("Welcome to DocVault"),
            "heading": _("Your email is confirmed"),
            "lines": [
                _("Your vault is ready. Upload your first document whenever you like."),
            ],
            "button": _("Open DocVault"),
            "url": url,
            "footer": _footer(),
        }

    _send(request, user, user.email, build)


# ── Cambiar el correo con confirmación ───────────────────────────────────────────────────


def start_email_change(request, user: User, new_email: str) -> bool:
    """Guarda el correo nuevo como pendiente, manda el enlace al nuevo y un aviso al actual."""
    user.pending_email = new_email
    user.save(update_fields=["pending_email"])
    token = tokens.make("email_change", {"uid": str(user.pk), "new": new_email})
    confirm_url = tokens.absolute(request, reverse("email_change_confirm", args=[token]))
    password_url = tokens.absolute(request, reverse("settings") + "?tab=security")

    def to_new(lang):
        return {
            "subject": _("Confirm your new DocVault email"),
            "heading": _("Confirm your new email"),
            "lines": [
                _(
                    "You asked to use this address for your DocVault account. Confirm it to finish the change."
                )
            ],
            "button": _("Confirm new email"),
            "url": confirm_url,
            "notes": [
                _("The link works once and expires in 24 hours."),
                _("If you did not ask for this, ignore this message: nothing changes."),
            ],
            "footer": _footer(),
        }

    def to_old(lang):
        return {
            "subject": _("Someone asked to change your DocVault email"),
            "heading": _("Email change requested"),
            "lines": [
                _("A change of the email of your account to %(email)s was requested.")
                % {"email": mask_email(new_email)},
                _("Until it is confirmed you keep signing in with this address."),
            ],
            "button": _("Change my password"),
            "url": password_url,
            "notes": [_("If it was not you, change your password now.")],
            "footer": _footer(),
        }

    sent = _send(request, user, new_email, to_new)
    _send(request, user, user.email, to_old)
    return sent


def confirm_email_change(token: str, request=None) -> User | None:
    """Aplica el cambio si el enlace es válido y sigue siendo el pendiente (un solo uso)."""
    data = tokens.read("email_change", token, settings.EMAIL_VERIFY_MAX_AGE)
    if not data:
        return None
    user = User.objects.filter(pk=data.get("uid"), pending_email=data.get("new")).first()
    if (
        user is None
        or User.objects.exclude(pk=user.pk).filter(email__iexact=user.pending_email).exists()
    ):
        return None
    user.email = user.username = user.pending_email
    user.pending_email = ""
    user.email_verified = True
    user.save(update_fields=["email", "username", "pending_email", "email_verified"])
    closed = devices.sign_out(user, list(user.devices.all()))
    log_ok("users", "email-change", user, "correo cambiado con el enlace", sessions=closed)
    return user


# ── Dispositivo nuevo ────────────────────────────────────────────────────────────────────

SALT = "docvault.device"


def device_id_from(request) -> uuid.UUID | None:
    raw = request.get_signed_cookie(
        settings.DEVICE_COOKIE_NAME, default=None, salt=SALT, max_age=settings.DEVICE_COOKIE_AGE
    )
    try:
        return uuid.UUID(raw) if raw else None
    except ValueError:
        return None


def remember_device(request, response, user: User) -> None:
    """Reconoce este navegador (cookie firmada de larga vida). Si es la primera vez que esta cuenta lo ve y no es su
    primer dispositivo, avisa por correo. Nunca rompe el inicio de sesión."""
    try:
        device_id = device_id_from(request) or uuid.uuid4()
        known = TrustedDevice.objects.filter(owner=user)
        first_ever = not known.exists()
        device, created = TrustedDevice.objects.get_or_create(
            owner=user,
            device_id=device_id,
            defaults={
                "user_agent": request.META.get("HTTP_USER_AGENT", "")[:300],
                "ip": activity.client_ip(request),
            },
        )
        response.set_signed_cookie(
            settings.DEVICE_COOKIE_NAME,
            str(device_id),
            salt=SALT,
            max_age=settings.DEVICE_COOKIE_AGE,
            httponly=True,
            samesite="Lax",
            secure=not settings.DEBUG,
        )
        if created and not first_ever and user.notify_new_device:
            send_new_device_alert(request, user, device)
    except Exception:
        log_error("users", "device", user, "no se pudo registrar el dispositivo")


def _alert_token(user: User, device: TrustedDevice) -> str:
    return tokens.make(
        "device_alert",
        {"uid": str(user.pk), "dev": str(device.device_id), "pw": user.password[-12:]},
    )


def send_new_device_alert(request, user: User, device: TrustedDevice) -> bool:
    token = _alert_token(user, device)
    not_me = tokens.absolute(request, reverse("device_alert", args=["not-me", token]))
    it_was_me = tokens.absolute(request, reverse("device_alert", args=["yes-me", token]))
    when = timezone.localtime().strftime("%Y-%m-%d %H:%M")
    what = devices.describe_device(device.user_agent) or ""

    def build(lang):
        place = " · ".join(
            part for part in (what or _("Unknown browser"), partial_ip(device.ip), when) if part
        )
        return {
            "subject": _("New sign-in to your DocVault account"),
            "heading": _("New sign-in"),
            "lines": [
                _("Your account was just opened on a device we had not seen before:"),
                place,
            ],
            "button": _("It was not me"),
            "url": not_me,
            "secondary_url": it_was_me,
            "secondary_label": _("Yes, it was me"),
            "notes": [
                _(
                    "If it was not you, press the button: we sign out every device and ask for a new password."
                ),
                _("You can turn off these alerts in Settings → Security."),
            ],
            "footer": _footer(),
        }

    return _send(request, user, user.email, build)


def read_alert(token: str) -> tuple[User, TrustedDevice | None] | None:
    """La cuenta y el dispositivo del enlace; no vale si la contraseña cambió desde que se envió."""
    data = tokens.read("device_alert", token, settings.NEW_DEVICE_ALERT_MAX_AGE)
    if not data:
        return None
    user = User.objects.filter(pk=data.get("uid")).first()
    if user is None or user.password[-12:] != data.get("pw"):
        return None
    device = TrustedDevice.objects.filter(owner=user, device_id=data.get("dev")).first()
    return user, device
