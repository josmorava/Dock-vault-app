"""Verificación en dos pasos con códigos de 6 dígitos que cambian cada 30 segundos (estándar TOTP, RFC 6238) y
códigos de respaldo de un solo uso.

El secreto vive en la base de datos, cifrado con una llave derivada de la clave secreta del proyecto; los códigos de
respaldo solo se guardan como huella. Un código aceptado no se acepta otra vez (`totp_last_step`). Tras acertar, el
navegador puede quedar «de confianza» 30 días con una cookie firmada que deja de valer si el secreto cambia.
"""

import base64
import hashlib
import hmac
import secrets
import struct
import time
from urllib.parse import quote

import segno
from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.utils import timezone

from .models import RecoveryCode, User

PERIOD = 30
DIGITS = 6
WINDOW = 1  # se tolera un intervalo antes y otro después (relojes algo desfasados)
RECOVERY_COUNT = 8
RECOVERY_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"  # sin 0/o/1/i/l
ISSUER = "DocVault"
TRUST_SALT = "docvault.two-factor-trust"


# ── Secreto cifrado ───────────────────────────────────────────────────────────────────────


def _fernet() -> Fernet:
    key = hashlib.sha256(b"docvault.two-factor|" + settings.SECRET_KEY.encode()).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def seal(secret: str) -> str:
    return _fernet().encrypt(secret.encode()).decode()


def unseal(value: str) -> str:
    try:
        return _fernet().decrypt(value.encode()).decode()
    except (InvalidToken, ValueError):
        return ""


def new_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode().rstrip("=")


def pretty_secret(secret: str) -> str:
    """Para teclearlo a mano: grupos de cuatro."""
    return " ".join(secret[i : i + 4] for i in range(0, len(secret), 4))


# ── Códigos de 6 dígitos ──────────────────────────────────────────────────────────────────


def code_at(secret: str, step: int) -> str:
    key = base64.b32decode(secret + "=" * (-len(secret) % 8))
    digest = hmac.new(key, struct.pack(">Q", step), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    value = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(value % 10**DIGITS).zfill(DIGITS)


def matching_step(secret: str, code: str, now: float | None = None) -> int | None:
    """El intervalo al que pertenece `code` (con tolerancia), o `None`."""
    code = "".join(code.split())
    if len(code) != DIGITS or not code.isdigit():
        return None
    current = int((time.time() if now is None else now) // PERIOD)
    for step in range(current - WINDOW, current + WINDOW + 1):
        if hmac.compare_digest(code_at(secret, step), code):
            return step
    return None


def check_totp(user: User, code: str) -> bool:
    """Acepta el código si es válido y no se usó ya; guarda el intervalo para que no se repita."""
    secret = unseal(user.totp_secret)
    step = matching_step(secret, code) if secret else None
    if step is None or step <= user.totp_last_step:
        return False
    user.totp_last_step = step
    user.save(update_fields=["totp_last_step"])
    return True


# ── Alta con QR ───────────────────────────────────────────────────────────────────────────


def otpauth_uri(user: User, secret: str) -> str:
    label = quote(f"{ISSUER}:{user.email}")
    return f"otpauth://totp/{label}?secret={secret}&issuer={quote(ISSUER)}&digits={DIGITS}&period={PERIOD}"


def qr_image(uri: str) -> str:
    """El QR como imagen SVG en una dirección `data:` (no hace falta insertar HTML en la página)."""
    return segno.make(uri, error="m").svg_data_uri(
        scale=4, border=2, dark="#000000", light="#ffffff"
    )


# ── Códigos de respaldo ───────────────────────────────────────────────────────────────────


def _normalize(code: str) -> str:
    return "".join(ch for ch in code.lower() if ch.isalnum())


def _digest(code: str) -> str:
    return hmac.new(
        settings.SECRET_KEY.encode(), b"recovery|" + _normalize(code).encode(), hashlib.sha256
    ).hexdigest()


def generate_recovery_codes(user: User) -> list[str]:
    """Sustituye los códigos de respaldo por 8 nuevos y los devuelve en claro (esta es la única vez que se ven)."""
    user.recovery_codes.all().delete()
    codes = []
    for _n in range(RECOVERY_COUNT):
        raw = "".join(secrets.choice(RECOVERY_ALPHABET) for _i in range(10))
        codes.append(f"{raw[:5]}-{raw[5:]}")
    RecoveryCode.objects.bulk_create([RecoveryCode(owner=user, digest=_digest(c)) for c in codes])
    return codes


def use_recovery_code(user: User, code: str) -> bool:
    if len(_normalize(code)) != 10:
        return False
    row = user.recovery_codes.filter(digest=_digest(code), used_at__isnull=True).first()
    if row is None:
        return False
    row.used_at = timezone.now()
    row.save(update_fields=["used_at"])
    return True


def recovery_left(user: User) -> int:
    return user.recovery_codes.filter(used_at__isnull=True).count()


def check_any(user: User, code: str) -> tuple[bool, bool]:
    """(vale, era de respaldo): primero el código de 6 dígitos, después uno de respaldo."""
    if check_totp(user, code):
        return True, False
    if use_recovery_code(user, code):
        return True, True
    return False, False


# ── Activar y desactivar ──────────────────────────────────────────────────────────────────


def enable(user: User, secret: str, step: int) -> list[str]:
    user.totp_secret = seal(secret)
    user.totp_enabled = True
    user.totp_enabled_at = timezone.now()
    user.totp_last_step = step  # el código con el que se confirmó no vuelve a valer
    user.save(update_fields=["totp_secret", "totp_enabled", "totp_enabled_at", "totp_last_step"])
    return generate_recovery_codes(user)


def disable(user: User) -> None:
    user.totp_secret = ""
    user.totp_enabled = False
    user.totp_enabled_at = None
    user.totp_last_step = 0
    user.save(update_fields=["totp_secret", "totp_enabled", "totp_enabled_at", "totp_last_step"])
    user.recovery_codes.all().delete()


# ── Navegador de confianza ────────────────────────────────────────────────────────────────


def _fingerprint(user: User) -> str:
    return f"{user.pk}:{hashlib.sha256(user.totp_secret.encode()).hexdigest()[:16]}"


def is_trusted(request, user: User) -> bool:
    value = request.get_signed_cookie(
        settings.TWO_FACTOR_COOKIE_NAME,
        default=None,
        salt=TRUST_SALT,
        max_age=settings.TWO_FACTOR_TRUST_DAYS * 24 * 3600,
    )
    return bool(value) and hmac.compare_digest(value, _fingerprint(user))


def trust_browser(response, user: User) -> None:
    response.set_signed_cookie(
        settings.TWO_FACTOR_COOKIE_NAME,
        _fingerprint(user),
        salt=TRUST_SALT,
        max_age=settings.TWO_FACTOR_TRUST_DAYS * 24 * 3600,
        httponly=True,
        samesite="Lax",
        secure=not settings.DEBUG,
    )


# ── Datos para Ajustes → Seguridad ────────────────────────────────────────────────────────

SETUP_KEY = "two_factor_setup"  # secreto en proceso de alta (cifrado), solo en la sesión
CODES_KEY = "two_factor_codes"  # códigos de respaldo recién creados: se enseñan una sola vez


def settings_props(request) -> dict:
    user = request.user
    setup = None
    sealed = request.session.get(SETUP_KEY)
    if sealed and not user.totp_enabled:
        secret = unseal(sealed)
        if secret:
            uri = otpauth_uri(user, secret)
            setup = {"secret": pretty_secret(secret), "qr": qr_image(uri)}
    new_codes = None
    if not request.headers.get("X-Inertia-Partial-Data"):  # una recarga parcial no se los lleva
        new_codes = request.session.pop(CODES_KEY, None)
    return {
        "enabled": user.totp_enabled,
        "enabled_at": user.totp_enabled_at.isoformat() if user.totp_enabled_at else None,
        "recovery_left": recovery_left(user) if user.totp_enabled else 0,
        "setup": setup,
        "new_codes": new_codes,
    }
