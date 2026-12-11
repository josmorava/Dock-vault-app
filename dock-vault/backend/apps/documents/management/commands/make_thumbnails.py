import io
import os
import uuid

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db.models import Q

from apps.core import storage
from apps.documents.models import Document


class Command(BaseCommand):
    help = (
        "Genera la miniatura de los documentos que no la tienen (por ejemplo, Word y Excel subidos antes "
        "de que existiera esa vista previa). Se puede ejecutar varias veces; no toca los que ya tienen. "
        "Con --office rehace además las de Word y Excel (por ejemplo, tras instalar LibreOffice, spec 02 R16)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--office", action="store_true", help="Rehacer también las miniaturas de Word y Excel."
        )

    def handle(self, *args, **options):
        made = skipped = 0
        docs = Document.objects.all()
        if not options["office"]:
            docs = docs.filter(Q(thumbnail="") | Q(thumbnail__isnull=True))
        for doc in docs.select_related("owner"):
            extension = os.path.splitext(doc.original_filename or doc.file.name)[1].lower()
            kind = storage.ALLOWED.get(extension, (None, None))[1]
            if doc.thumbnail and kind != "office":
                continue  # con --office, las imágenes y PDF que ya tienen miniatura se dejan como están
            if kind is None:
                skipped += 1
                continue
            try:
                data = doc.file.read()
            except Exception:
                skipped += 1
                continue
            finally:
                doc.file.close()
            jpeg = storage.make_jpeg(io.BytesIO(data), kind, user=doc.owner, extension=extension)
            if not jpeg:
                skipped += 1
                continue
            if doc.thumbnail:
                doc.thumbnail.delete(
                    save=False
                )  # la miniatura anterior no se queda huérfana en el almacenamiento
            doc.thumbnail.save(f"thumb-{uuid.uuid4().hex[:8]}.jpg", ContentFile(jpeg), save=False)
            doc.save(update_fields=["thumbnail"])
            made += 1
        self.stdout.write(f"Miniaturas creadas: {made} · sin miniatura posible: {skipped}")
