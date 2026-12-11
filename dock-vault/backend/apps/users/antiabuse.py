"""Defensas sencillas contra el abuso del registro y de «Olvidé mi contraseña»: correos desechables y campo trampa."""

# Dominios de correo temporal muy usados. No pretende ser exhaustiva: frena lo evidente sin depender de un servicio.
DISPOSABLE_DOMAINS = frozenset(
    """
    mailinator.com guerrillamail.com guerrillamail.net guerrillamail.org sharklasers.com grr.la 10minutemail.com
    10minutemail.net temp-mail.org tempmail.com tempmail.net tempmailo.com yopmail.com yopmail.net yopmail.fr
    trashmail.com trashmail.net throwawaymail.com getnada.com nada.email dispostable.com maildrop.cc mintemail.com
    fakeinbox.com emailondeck.com mohmal.com moakt.com spamgourmet.com mytemp.email tempr.email tmpmail.org
    tmpmail.net burnermail.io discard.email discardmail.com anonbox.net mailnesia.com mailcatch.com spambox.us
    inboxkitten.com tempinbox.com e4ward.com jetable.org guerrillamailblock.com
    """.split()
)


def is_disposable(email: str) -> bool:
    domain = email.rsplit("@", 1)[-1].strip().lower()
    return domain in DISPOSABLE_DOMAINS


def honeypot_tripped(value) -> bool:
    """Los formularios llevan un campo oculto («website») que una persona nunca ve ni rellena; un robot sí."""
    return bool(str(value or "").strip())
