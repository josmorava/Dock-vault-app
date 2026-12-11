"""Envía el correo de vencimientos: documentos y notas que entran en «por vencer» o ya vencieron.

En producción lo lanza el planificador una vez al día; en desarrollo, `make expiry-emails`.
"""

from django.core.management.base import BaseCommand

from apps.core import expiry_emails


class Command(BaseCommand):
    help = "Send the expiry email digest (documents and notes about to expire or expired)."

    def handle(self, *args, **options):
        sent = expiry_emails.send_due_emails()
        self.stdout.write(f"send_expiry_emails: {sent} correo(s) enviado(s)")
